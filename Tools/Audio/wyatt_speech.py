# /// script
# requires-python = ">=3.10"
# dependencies = ["pocketsphinx==5.1.1", "imageio-ffmpeg==0.6.0"]
# ///
"""Audition the two voiced v1_flirt lines and align them to Wyatt's mouth controls."""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import re
import subprocess
import urllib.error
import urllib.request
import wave

import imageio_ffmpeg
from pocketsphinx import Decoder

from generate_vo import ROOT, DIALOGUE, speakable, speaker_of

OUT = Path(ROOT) / "Saved/WyattSpeech"
SELECTED = Path(ROOT) / "docs/Attachments/Wyatt/Speech/ShySparky"
MODEL = "gemini-3.8-flash-tts"
SHY_SPARKY = "voice_ouo06sip3bob"
CAST = ("A 26-year-old man from Wollongong, natural general Australian accent. "
        "Warm low baritone, gentle and conversational, speaking close to one person. ")
DIRECTION = {
    1: ("A little startled, then delighted by the compliment. Stumble over the two "
        "questions in quick succession. Pause after Okay. Lean in and put a clear, "
        "playful emphasis on You're, as if blaming them for the sparks."),
    2: ("Suddenly very self-conscious. Rush the question, a tiny mortified Sorry, then "
        "slow down and admit it might be you. Land technically a fire hazard with dry sincerity."),
}


def generate(text, style, voice):
    body = {
        "model": MODEL,
        "input": [{"type": "user_input", "content": [{
            "type": "text", "text": text,
            "annotations": [{"type": "speech_metadata", "style": style}],
        }]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            result = json.load(response)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Gemini HTTP {e.code}: {e.read().decode()[:400]}") from None
    chunks = [c["data"] for step in result["steps"] if step["type"] == "model_output"
              for c in step["content"] if c["type"] == "audio"]
    if not chunks:
        raise ValueError("Gemini returned no audio")
    return base64.b64decode(chunks[-1])


def align(wav, text, segments=None, pronunciations=None):
    pcm = subprocess.check_output([
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(wav),
        "-ar", "16000", "-ac", "1", "-f", "s16le", "-"])
    words = re.findall("[a-z]+(?:'[a-z]+)*", text.lower())
    if not segments:
        return align_phrase(pcm, words, 0, pronunciations)
    # Selected recordings have breaths and false starts. Limit each search to
    # its spoken phrase while keeping the phone times relative to the full WAV.
    phones = []
    cursor = 0
    for start, end, first, stop in segments:
        if first != cursor or not first < stop <= len(words) or not 0 <= start < end <= len(pcm) / 32000:
            raise ValueError(f"Invalid phrase boundaries for {wav}")
        cursor = stop
        chunk = pcm[round(start * 16000) * 2:round(end * 16000) * 2]
        phones.extend(align_phrase(chunk, words[first:stop], start, pronunciations))
    if cursor != len(words):
        raise ValueError(f"Missing final words for {wav}")
    return phones


def align_phrase(pcm, words, offset, pronunciations=None):
    # Retry short phones at a finer acoustic frame rate if the state alignment
    # cannot fit all of the requested words in the first pass.
    for rate in (100, 125, 160):
        try:
            return _decode_phrase(pcm, words, offset, pronunciations, rate)
        except RuntimeError:
            pass
    # State alignment can lose the path in a long silence. Use word-level
    # boundaries to split the waveform there without cutting a phone.
    decoder = _decoder(words, pronunciations, 100)
    decoder.start_utt()
    decoder.process_raw(pcm, full_utt=True)
    decoder.end_utt()
    spoken = [s for s in decoder.seg() if not s.word.startswith("<")]
    if [s.word.split("(")[0] for s in spoken] != words:
        raise RuntimeError(f"Cannot align {words}")
    if len(words) > 1:
        split = max(range(1, len(words)), key=lambda i: spoken[i].start_frame - spoken[i-1].end_frame)
        sample = 160 * ((spoken[split-1].end_frame + 1 + spoken[split].start_frame) // 2)
        try:
            return (align_phrase(pcm[:2*sample], words[:split], offset, pronunciations)
                    + align_phrase(pcm[2*sample:], words[split:], offset + sample / 16000, pronunciations))
        except RuntimeError:
            pass
    # If a tiny interjection disappears when isolated, retain the parent
    # word boundaries and evenly space dictionary phones within each word.
    phones = []
    for index, (segment, word) in enumerate(zip(spoken, words), 1):
        start = offset + segment.start_frame / 100
        sounds = decoder.lookup_word(word).split()
        step = (segment.end_frame + 1 - segment.start_frame) / (100 * len(sounds))
        phones.extend(dict(word=word, index=index, phone=sound, start=start + i * step, end=start + (i+1) * step)
                      for i, sound in enumerate(sounds))
    return phones


def _decoder(words, pronunciations, rate):
    decoder = Decoder(loglevel="FATAL", frate=rate, beam=1e-100, pbeam=1e-100)
    for word in sorted(set(words)):
        if not decoder.lookup_word(word):
            decoder.add_word(word, (pronunciations or {})[word])
    decoder.set_align_text(" ".join(words))

    return decoder


def _decode_phrase(pcm, words, offset, pronunciations, rate):
    decoder = _decoder(words, pronunciations, rate)

    def decode():
        decoder.start_utt()
        decoder.process_raw(pcm, full_utt=True)
        decoder.end_utt()

    decode()
    decoder.set_alignment()
    decode()
    phones = []
    decoded = []
    for w in decoder.get_alignment():
        if not w.name.startswith("<"):
            decoded.append(w.name.split("(")[0])
        for p in w:
            phones.append(dict(word=w.name, index=len(decoded), phone=p.name, start=offset + p.start / rate,
                               end=offset + (p.start + p.duration) / rate))
    if decoded != words:
        raise RuntimeError(f"Incomplete alignment for {words}")
    return phones


def encode(folder):
    # Stop at this performance's duration even if a previous take had more frames.
    duration = json.loads((folder / "timing.json").read_text())["seconds"]
    for i in range(1, math.ceil(duration * 24) + 1):
        if not (folder / "frames" / f"wyatt_{i:04d}.jpg").is_file():
            raise SystemExit(f"Render missing frame {i} before encoding.")
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y",
        "-framerate", "24", "-start_number", "1", "-i", str(folder / "frames/wyatt_%04d.jpg"),
        "-i", str(folder / "performance.wav"), "-t", str(duration),
        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(folder / "Wyatt.mp4")
    ], check=True)


def prepare_take(wav, text, style, voice, generate_missing):
    info = wav.with_suffix(".json")
    take = dict(model=MODEL, voice=voice, text=text, style=style)
    if not wav.exists() and generate_missing:
        if not os.environ.get("GEMINI_API_KEY"):
            raise SystemExit("Set GEMINI_API_KEY to request new takes.")
        wav.write_bytes(generate(text, style, voice))
        info.write_text(json.dumps(take, indent=2))
    if not wav.exists() or not info.exists() or json.loads(info.read_text()) != take:
        raise SystemExit(f"Missing or stale take {wav}. Move stale files aside and run --generate.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--generate", action="store_true", help="request missing takes from Gemini")
    mode.add_argument("--encode", action="store_true", help="combine the Blender frames with the WAV")
    parser.add_argument("--baseline", action="store_true", help="use casting alone without acting notes")
    parser.add_argument("--voice", default=SHY_SPARKY, help="Gemini voice (default: Shy Sparky)")
    args = parser.parse_args()
    designed = args.voice.startswith("voice_")
    if not re.fullmatch(r"(?:voice_[A-Za-z0-9_-]+|[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)", args.voice):
        parser.error("Use a prebuilt voice name, library ID or Gemini voice_ ID")
    script = json.loads((Path(DIALOGUE) / "wyatt.json").read_text())
    folder = OUT / args.voice / ("baseline" if args.baseline else "clear")
    if args.encode:
        return encode(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines = []
    for i, direction in DIRECTION.items():
        raw = script["nodes"]["v1_flirt"]["lines"][i]
        who, line = speaker_of(raw, script.get("speakers", []))
        text = speakable(line, script["name"])
        if who != "hunk" or not text:
            raise ValueError(f"Expected Wyatt at v1_flirt/{i}")
        name = f"VO_wyatt_v1_flirt_{i}.wav"
        segments, gain = None, 0
        if args.voice == SHY_SPARKY and not args.baseline:
            wav = SELECTED / name
            meta = json.loads(wav.with_suffix(".json").read_text())
            if (meta["voice"], meta["text"], meta["model"]) != (args.voice, text, MODEL):
                raise SystemExit(f"Selected recording no longer matches {text!r}")
            segments, gain = meta["segments"], meta["gain_db"]
        else:
            wav = folder / name
            if designed:
                style = "Conversational." if args.baseline else direction
            else:
                style = CAST.strip() if args.baseline else CAST + direction
            prepare_take(wav, text, style, args.voice, args.generate)
        with wave.open(str(wav)) as audio:
            if (audio.getnchannels(), audio.getframerate(), audio.getsampwidth()) != (1, 24000, 2):
                raise ValueError(f"Unexpected format for {wav}")
            samples = audio.readframes(audio.getnframes())
        if gain:
            samples = subprocess.check_output([
                imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(wav),
                "-af", f"volume={gain}dB", "-f", "s16le", "-"])
        phones = align(wav, text, segments)
        print(wav.name, len(phones), "phones")
        lines.append((wav.name, samples, phones))

    # Give the actor a lead-in, a reaction beat between lines and a tail.
    timeline = []
    with wave.open(str(folder / "performance.wav"), "wb") as track:
        track.setparams((1, 2, 24000, 0, "NONE", ""))
        for name, samples, phones in lines:
            track.writeframes(bytes(24000))
            timeline.append(dict(file=name, start=track.tell() / 24000, phones=phones))
            track.writeframes(samples)
        track.writeframes(bytes(33600))
        seconds = track.tell() / 24000
    (folder / "timing.json").write_text(json.dumps(dict(seconds=seconds, lines=timeline), indent=2))


if __name__ == "__main__":
    main()
