# /// script
# requires-python = ">=3.10"
# dependencies = ["pocketsphinx==5.1.1", "imageio-ffmpeg==0.6.0"]
# ///
"""Generate or verify three Shy Sparky reads of each Wyatt line. Offline by default."""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import io
import json
import os
from pathlib import Path
import random
import threading
import time
import wave

import generate_vo
from wyatt_speech import ROOT, MODEL, SHY_SPARKY, SELECTED, generate

ROOT = Path(ROOT)
OUT = ROOT / "Art Source/Audio/Auditions/Wyatt"
CUES = json.loads((ROOT / "Content/ICanFixHim/Data/Expressions/wyatt.json").read_text())["cues"]
FEEL = {
    "Flustered": "Caught out. Try to recover your composure as the words tumble out.",
    "Apology": "Instinctively apologetic, eager to make it right.",
    "Bashful": "A shy upward catch, checking her reaction.",
    "Flirty": "A little spark of delight. Surprise yourself by flirting back.",
    "Concerned": "Gently worried. Let her hear how much this matters.",
    "Hurt": "The truth stings. Keep your voice small but clear.",
    "Tender": "Trust her with something personal. Warm and close.",
    "Thoughtful": "Find the thought as you go. A small beat when it clicks.",
    "Resolute": "Firm and quietly brave. Finish the thought without asking permission.",
    "Skeptical": "Dry disbelief, the tiniest hint of a raised eyebrow.",
    "Jealous": "Trying very hard to hide a pang of jealousy.",
    "Annoyed": "A rare flash of irritation slips through the politeness.",
    "Full Smile": "A wide delighted grin in the voice.",
    "Warm": "Affectionate, open and quietly happy.",
    "Welcome": "Friendly and eager with an audible smile.",
    "Alert": "Quick, intent, a little startled.",
    "Squint": "Peer at her with bemused uncertainty.",
}
BEATS = {
    "v1_2": "You just fell out of a fuse box. Startled rush of greetings, then genuine confusion.",
    "v1_4": "Try to salvage this introduction. Realise the pun is going wrong halfway through.",
    "v1_fire_0": "Defend the tiny fire in a rush of increasingly absurd logic.",
    "v2_push_2": "A burst of technical fluency gives way to dread. Trail off at the end.",
    "v3_wall_4": "The name slipped out and you genuinely have no idea who he is.",
    "v3_wollongong_0": "Sudden joy at remembering home. The chicken shop is the best part.",
    "v3_wollongong_2": "First delighted recognition, then the second time it hits you how much you missed it.",
    "v3_gary_5": "Quiet and utterly deadpan. Pronounce Y2K as why two kay.",
    "v3_ask_0": "Plead gently then speed up, confident in your craft as you list the parts.",
    "v3_ask_4": "Start to apologise, stop yourself, repeat the thought with quiet conviction.",
    "v4_love_2": "The first love slips out. Choose the second one deliberately.",
    "v4_no_0": "One urgent, full-voiced shout to stop someone you love. A single word.",
    "v4_no_2": "Still shaken. Catch that reflex apology and stand your ground.",
    "v4_no_3": "Urgent and crystal clear. Let fear break through in the last three words.",
    "v4_no_4": "Calm, absolute conviction. You finally said it after twenty-seven years.",
    "v4_fix_5": "The hum stopped for the first time in decades. Awed relief.",
    "v4_rf_no_1": "You love her and have made a painful decision. Stay gentle and firm.",
    "v4_rf_no_2": "This goodbye hurts. Hold the boundary with kindness.",
    "v4_rs_1": "Relief and joy at choosing to stay of your own free will.",
}
READS = [
    "Natural, conversational timing. Let the moment happen without pushing it.",
    "A quicker, more impulsive response, connected phrases, clear consonants. React immediately.",
    "A more intimate, measured read. Let a little silence in before the key thought. Fully voiced.",
]


def jobs():
    lines = generate_vo.collect({"wyatt"})
    for script, node, index, _, text in lines:
        cue = CUES[node][index] if script == "wyatt" else "Warm"
        feeling = BEATS.get(f"{node}_{index}", FEEL.get(cue.split(">")[-1], "Gentle and sincere."))
        for num, read in enumerate(READS, 1):
            key = f"VO_{script}_{node}_{index}"
            style = feeling + " " + read
            if node == "v4_no" and index == 0:
                style = [feeling, "A single sharp frightened cry. Stop her immediately.",
                         "One low, unwavering command. All the force you have."][num-1]
            seed = None
            if num == 1 and node in ("v1_flirt", "v3_ask"):
                source = (SELECTED / key if node == "v1_flirt" else
                          ROOT / f"Saved/WyattSpeech/Casting/mousy_{node}_{index}")
                if source.with_suffix(".json").exists() and source.with_suffix(".wav").exists():
                    info = json.loads(source.with_suffix(".json").read_text())
                    if (info["text"], info["voice"], info["model"]) == (text, SHY_SPARKY, MODEL):
                        seed = source.with_suffix(".wav")
                        style = info["style"]
            yield dict(key=key, script=script, node=node, index=index, text=text, cue=cue,
                       take=num, style=style, voice=SHY_SPARKY, model=MODEL,
                       file=f"Take{num}/{key}.wav"), seed


def inspect(data):
    with wave.open(io.BytesIO(data)) as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, 24000):
            raise ValueError(f"Unexpected WAV format: {w.getparams()}")
        pcm = w.readframes(w.getnframes())
        if len(pcm) != 2*w.getnframes() or len(pcm) < 4800:
            raise ValueError("Incomplete recording")
    samples = array('h', pcm)
    peak = max(max(samples), -min(samples))
    if peak < 100:
        raise ValueError("Silent recording")
    return dict(seconds=len(samples)/24000, peak=peak, sha256=hashlib.sha256(pcm).hexdigest())


stop = threading.Event()
gate = threading.Lock()
next_start = 0.0


def synthesize(job):
    global next_start
    # Tier 1 grants ten requests per minute, including retries.
    with gate:
        if stop.wait(max(0, next_start - time.monotonic())):
            raise RuntimeError("Stopped")
        next_start = time.monotonic() + 6.05
    return generate(job['text'], job['style'], SHY_SPARKY)


def record(job, seed, generate_missing):
    path = OUT / job['file']
    if path.exists():
        return {**job, **inspect(path.read_bytes())}
    if not seed and not generate_missing:
        raise ValueError("missing")
    for attempt in range(7):
        if stop.is_set():
            raise RuntimeError("Stopped")
        try:
            data = seed.read_bytes() if seed else synthesize(job)
            stats = inspect(data)
            break
        except (Exception, SystemExit) as e:
            msg = str(e)
            if stop.is_set() or seed or 'HTTP 401' in msg or 'HTTP 403' in msg or 'perday' in msg.lower().replace(' ', ''):
                stop.set()
                raise RuntimeError(msg)
            if attempt == 6 or 'HTTP 400' in msg:
                raise RuntimeError(msg)
            delay = min(120, (15 if "429" in msg else 2)*2**attempt) + random.random()*3
            print("Retry", path.name, round(delay), msg[:180], flush=True)
            stop.wait(delay)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(data)
    tmp.replace(path)
    return {**job, **stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.generate and not os.environ.get("GEMINI_API_KEY"):
        parser.error("Missing GEMINI_API_KEY")
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = list(jobs())
    manifest = OUT / "takes.json"
    rows = [job for job, seed in tasks]
    if manifest.exists():
        previous = json.loads(manifest.read_text())
        fields = ('key', 'take', 'text', 'voice', 'model')
        if [[r[k] for k in fields] for r in previous] != [[r[k] for k in fields] for r in rows]:
            raise SystemExit("Dialogue or voice changed. Preserve old recordings before regenerating.")
        for row, old in zip(rows, previous):
            # A pickup replaces a read without invalidating exports from the original audition.
            if old['file'] not in (row['file'], 'Pickups/' + row['file']):
                raise SystemExit(f"Unexpected take path: {old['file']}")
            row['file'] = old['file']
            row['style'] = old['style']
            if 'recorded_prompt' in old and (OUT / row['file']).exists():
                row['recorded_prompt'] = old['recorded_prompt']
    else:
        manifest.write_text(json.dumps(rows, indent=2, ensure_ascii=False)+'\n')
    print(len(tasks), "takes", flush=True)
    done = 0
    with ThreadPoolExecutor(args.workers) as pool:
        futures = {pool.submit(record, job, seed, args.generate):i for i,(job,seed) in enumerate(tasks)}
        for future in as_completed(futures):
            i = futures[future]
            try:
                rows[i] = future.result()
                done += 1
                if done % 15 == 0:
                    print(done, "verified", time.strftime("%H:%M:%S"), flush=True)
            except Exception as e:
                if str(e) != "Stopped":
                    print("ERROR",rows[i]["file"],str(e)[:400],flush=True)
    tmp = manifest.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=2, ensure_ascii=False)+'\n')
    tmp.replace(manifest)
    print(done, "of",len(rows),"verified",sum(r.get('seconds',0) for r in rows),"seconds")
    if done != len(rows) or len({r['sha256'] for r in rows}) != done:
        raise SystemExit("Incomplete or duplicate recordings")


if __name__ == '__main__':
    main()
