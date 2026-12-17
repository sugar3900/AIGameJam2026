# /// script
# requires-python = ">=3.11"
# dependencies = ["pocketsphinx==5.1.1", "imageio-ffmpeg==0.6.0", "numpy", "pyloudnorm"]
# ///
"""Master selected Wyatt takes and bake dialogue animation. Offline, no TTS requests."""
import base64
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import math
import wave

import numpy as np
import pyloudnorm

import generate_vo
from wyatt_visemes import CHANNELS, speech
from wyatt_speech import align, SELECTED
from wyatt_takes import OUT as AUDITIONS, ROOT, inspect

VO = Path(generate_vo.OUT)
CACHE = ROOT / "Saved/WyattSpeech/Alignment"
DATA = ROOT / "Content/ICanFixHim/Data"
LEXICON = {
    "backfeeds": "B AE K F IY D Z", "breaker's": "B R EY K ER Z", "bzzt": "B Z T",
    "dodgy": "D AA JH IY", "everyone'll": "EH V R IY W AH N AH L",
    "everything'd": "EH V R IY TH IH NG D", "faceplate": "F EY S P L EY T",
    "faceplates": "F EY S P L EY T S", "flicked": "F L IH K T", "g'day": "G AH D EY",
    "heater's": "HH IY T ER Z", "lamp's": "L AE M P S", "lukey": "L UW K IY",
    "minimum's": "M IH N AH M AH M Z", "pruitt's": "P R UW IH T S", "socket's": "S AA K AH T S",
    "technique's": "T EH K N IY K S", "them's": "DH EH M Z", "wiring's": "W AY R IH NG Z",
    "wollongong": "W AA L AH N G AA NG",
}


def selected():
    picks = json.loads((AUDITIONS / "Wyatt-recommended.json").read_text())
    takes = {r["file"]: r for r in json.loads((AUDITIONS / "takes.json").read_text())}
    lines = {f"VO_{s}_{n}_{i}": t for s, n, i, _, t in generate_vo.collect({"wyatt"})}
    if picks.keys() != lines.keys():
        raise ValueError(f"Selection and dialogue differ: {picks.keys() ^ lines.keys()}")
    for key, text in lines.items():
        row = takes[picks[key]]
        if row["key"] != key or row["text"] != text or inspect((AUDITIONS / row["file"]).read_bytes())["sha256"] != row["sha256"]:
            raise ValueError(f"Stale or mismatched take for {key}")
        yield row


def prepare(row):
    key = row["key"]
    src = AUDITIONS / row["file"]
    text = row["text"].lower().replace("1998", "nineteen ninety eight").replace(
        "1999", "nineteen ninety nine").replace("y2k", "why two kay")
    # Keep the two manually marked breaths from the Blender audition, only for those exact reads.
    reference = SELECTED / (key + ".wav")
    segments = None
    if reference.exists() and reference.read_bytes() == src.read_bytes():
        segments = json.loads(reference.with_suffix(".json").read_text())["segments"]
    cache = CACHE / (key + ".json")
    digest = hashlib.sha256(json.dumps(["v2", row["sha256"], text, segments, LEXICON]).encode()).hexdigest()
    saved = json.loads(cache.read_text()) if cache.exists() else {}
    if saved.get("digest") != digest:
        try:
            phones = align(src, text, segments, LEXICON)
        except Exception as error:
            raise RuntimeError(f"{key}: {error}") from error
        if not phones or not any(p["phone"] != "SIL" for p in phones):
            raise ValueError(f"No phones for {key}")
        saved = dict(digest=digest, phones=phones)
        cache.write_text(json.dumps(saved))
    return saved["phones"]


def master(row):
    # Gain only below the soft knee. Keep the original sample clock, including breaths.
    with wave.open(str(AUDITIONS / row["file"])) as f:
        audio = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2") / 32768.
    target = {"VO_wyatt_v4_no_0": -15, "VO_wyatt_v1_aside_mystery_3": -21,
              "VO_wyatt_v3_paper_4": -20}.get(row["key"], -18)
    meter = pyloudnorm.Meter(24000, block_size=min(.4, len(audio) / 24000.))
    audio *= 10 ** ((target - meter.integrated_loudness(audio)) / 20)
    hot = np.abs(audio) > .75
    audio[hot] = np.sign(audio[hot]) * (.75 + .20 * np.tanh((np.abs(audio[hot]) - .75) / .20))
    ramp = np.linspace(0, 1, 96)
    audio[:96] *= ramp
    audio[-96:] *= ramp[::-1]
    return audio


def acting_beats(key, phones, marks, poses):
    # Word occurrence numbers refer to the script, including stutters.
    anchors = {"@": 0.}
    counts = {}
    previous = None
    for p in phones:
        word = p["word"].split("(")[0]
        identity = (word, p["index"])
        if identity != previous and not word.startswith("<"):
            count = counts[word] = counts.get(word, 0) + 1
            anchors[word if count == 1 else f"{word}#{count}"] = p["start"]
        previous = identity
    beats = []
    last = 0.
    for mark, pose in marks:
        if mark not in anchors or pose not in poses or (mark == "@") != (not beats):
            raise ValueError(f"{key}: bad acting cue {mark} {pose}")
        onset = anchors[mark]
        if beats and onset - last < .28:
            raise ValueError(f"{key}: crowded or reversed beat at {mark}")
        # Land on the word. Let a change of heart take longer than a startle.
        ease = .18 if pose in ("Alert", "Surprised", "Flustered", "Wink", "Laugh") else .34
        # Let the eyelid close fully before opening out into the next beat.
        opening = .11 if pose == "Wink" else .18
        blend = min(ease, (onset - last) * .56) if beats else opening
        if len(beats) == 1:
            # Keep the first reaction visible for at least two 30 fps frames.
            beats[0][2] = min(beats[0][2], round(onset - blend - .08, 3))
        beats.append([round(max(0., onset - blend), 3), pose, round(blend, 3)])
        last = onset
    if any(a[0] + a[2] > b[0] for a, b in zip(beats, beats[1:])):
        raise ValueError(f"{key}: overlapping blends")
    if beats and beats[-1][1] in ("Wink", "Laugh"):
        raise ValueError(f"{key}: missing hold after accent")
    return beats


def bake(key, pcm, phones, marks, poses):
    samples = np.frombuffer(pcm, dtype="<i2") / 32768.
    seconds = len(samples) / 24000
    frames = bytearray()
    for i in range(math.ceil(seconds * 50) + 1):
        t = i / 50
        # A forced vowel can span dead air. Close on a quiet gap, retaining
        # consonants and the 35 ms anticipatory movement before the next word.
        center = round((t + .035) * 24000)
        region = samples[max(0, center - 1200):center + 1200]
        gain = min(1., np.max(np.abs(region), initial=0.) / .009)
        mouth = speech(phones, t)
        frames.extend(round(255 * gain * mouth.get(name, 0)) for name in CHANNELS)
    if not any(frames):
        raise ValueError(f"No speech motion on {key}")
    return dict(seconds=seconds, beats=acting_beats(key, phones, marks, poses),
                mouth=base64.b64encode(frames).decode("ascii"))


def main():
    rows = list(selected())
    CACHE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(prepare, row) for row in rows]
        phones = []
        for j in jobs:
            try:
                phones.append(j.result())
            except Exception as e:
                print(e, flush=True)
        if len(phones) != len(rows):
            raise SystemExit("Incomplete alignment")
    score = json.loads((AUDITIONS / "Acting.json").read_text())
    poses = json.loads((DATA / "Expressions/wyatt.json").read_text())["poses"]
    # Finish validation and baking before touching any of the live VO files.
    masters = {}
    tracks = {}
    for row, line in zip(rows, phones, strict=True):
        key = row["key"]
        masters[key] = np.round(master(row) * 32767).astype("<i2").tobytes()
        if row["script"] == "wyatt":
            tracks[key] = bake(key, masters[key], line, score.get(key, []), poses)
    if score.keys() - tracks.keys():
        raise ValueError(f"Obsolete acting cues: {score.keys() - tracks.keys()}")
    manifest_path = VO / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for row in rows:
        rel = row["script"] + "/" + row["key"] + ".wav"
        out = VO / rel
        out.parent.mkdir(exist_ok=True, parents=True)
        pcm = masters[row["key"]]
        digest = hashlib.sha256(pcm).hexdigest()
        if not out.exists() or inspect(out.read_bytes())["sha256"] != digest:
            with wave.open(str(out), "wb") as f:
                f.setparams((1, 2, 24000, 0, "NONE", ""))
                f.writeframes(pcm)
        manifest[rel] = dict(hash=digest, voice="wyatt", text=row["text"], take=row["file"])
    generate_vo.write_manifest(manifest_path, manifest)
    out = DATA / "Speech/wyatt.json"
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text("{\n" + ",\n".join("  " + json.dumps(k) + ": " + json.dumps(v, separators=(",", ":"))
                                       for k, v in tracks.items()) + "\n}\n")
    print(f"Mastered {len(rows)} lines, animated {len(tracks)}, with word cues on {len(score)}.")


if __name__ == "__main__":
    main()
