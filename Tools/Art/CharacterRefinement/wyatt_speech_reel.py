"""Render the v1_flirt audition from Wyatt.blend in memory. See Wyatt speech experiment.md."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from studio import frame, studio
from wyatt_reel import animate

FPS = 24
sys.path.insert(0, str(HERE.parents[1] / "Audio"))
from wyatt_visemes import CHANNELS, speech


def mix(a, b, amount):
    return {k: a.get(k, 0) * (1 - amount) + b.get(k, 0) * amount for k in a.keys() | b.keys()}


def performance(track, face):
    poses = face["poses"]
    first, second = track["lines"]

    def onset(line, word):
        return line["start"] + next(p["start"] for p in line["phones"]
                                    if p["word"].split("(")[0] == word)

    me, oh, okay, current = [onset(first, w) for w in ("me", "oh", "okay", "current")]
    hot, sorry, might, tech, fire = [onset(second, w) for w in ("hot", "sorry", "might", "technically", "fire")]
    flirt, bashful = face["cues"]["v1_flirt"][1:]
    # The beats are specific to this scene. Anchor them to words so pauses can vary by take.
    beats = [(0, "Listening"), (first["start"] + .08, "Alert"), (me, "Surprised"),
             (oh, "Warm"), (okay, flirt), (current, flirt), (second["start"], "Flustered"),
             (hot, "Alert"), (sorry, bashful), (might, "Concerned"), (tech, "Thoughtful"),
             (fire, bashful), (track["seconds"], bashful)]
    head = [(0, 0, 0, 0), (first["start"] + .2, -3, 3, -4), (me + .09, 2, -4, 4),
            (oh, 0, 2, 1), (okay + .1, -5, -3, -6), (current, 3, 1, -2),
            (current + .45, 1, -2, 1), (second["start"], 0, 3, 0), (hot + .2, 7, 1, 4),
            (sorry, -5, -6, -3), (might, -2, -2, -4), (tech, 1, 2, 0),
            (fire + .12, 2, -4, 3), (track["seconds"], 0, -2, 4)]
    timing = {"expressions": [], "head_frame_yaw_pitch_roll": [], "gaze_frame_x_z": []}
    for t, yaw, pitch, roll in head:
        f = 1 + round(t * FPS)
        timing["head_frame_yaw_pitch_roll"].append((f, yaw, pitch, roll))
        # Counter-rotate to maintain eye contact except during the embarrassed glance.
        glance = poses[bashful] if t == sorry else {}
        timing["gaze_frame_x_z"].append((f, glance.get("Gaze X", 0) - yaw, glance.get("Gaze Z", 0) - pitch))

    for f in range(1, math.ceil(track["seconds"] * FPS) + 1):
        t = (f - 1) / FPS
        (a, start), (b, end) = next((u, v) for u, v in zip(beats, beats[1:]) if t < v[0])
        phase = max(0, 1 - (b - t) / min(.38, b - a))
        pose = mix(poses[start], poses[end], phase * phase * (3 - 2 * phase))
        line = first if t < second["start"] - .2 else second
        mouth = speech(line["phones"], t - line["start"])
        # Preserve the expressive corners and let the lips seal even through a smile.
        for key in list(pose):
            if key.startswith(("mouthSmile", "mouthFrown")):
                pose[key] *= .78 - .44 * mouth.get("mouthPucker", 0)
        pose["mouthSmileTeeth"] = 0
        for key in CHANNELS:
            pose[key] = mouth.get(key, 0)
        for blink in (oh - .24, second["start"] - .16, sorry - .2, tech - .18):
            closed = max(0, 1 - abs(t - blink) / .105)
            for key in ("eyeBlinkLeft", "eyeBlinkRight"):
                pose[key] = max(pose.get(key, 0), closed)
        timing["expressions"].append(dict(frame=f, pose="Neutral", override=pose))
    return timing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--preview", action="store_true", help="open the animated shot for playback")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    folder = args.folder.resolve()
    track = json.loads((folder / "timing.json").read_text())
    face = json.loads((HERE.parents[2] / "Content/ICanFixHim/Data/Expressions/wyatt.json").read_text())
    s = bpy.context.scene
    camera = studio(s, 3)
    frame(camera, (0, -4, 159.5), 36, 0, 0)
    s.render.resolution_x = s.render.resolution_y = 512
    s.cycles.max_bounces = 5
    s.cycles.use_animated_seed = False
    s.objects["Glasses"].hide_render = False
    timing = performance(track, face)
    animate(s, s.objects["Wyatt"], s.objects["Armature"], face["poses"], timing)
    s.frame_end = len(timing["expressions"])
    if args.preview:
        editor = s.sequence_editor_create()
        editor.strips.new_sound("Wyatt", str(folder / "performance.wav"), 1, 1)
        s.sync_mode = "AUDIO_SYNC"
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"
                space.shading.type = "SOLID"
                space.shading.color_type = "TEXTURE"
        return
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 96
    s.render.filepath = str(folder / "frames" / "wyatt_")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
