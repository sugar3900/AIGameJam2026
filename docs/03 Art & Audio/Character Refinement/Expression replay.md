---
tags: [art, characters, animation, blender]
status: implemented
---
# Recreate Wyatt’s expression reel

[Watch the original MP4](../../Attachments/Wyatt/wyatt-expressions.mp4) · [Neutral source](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Studio/Wyatt.blend) · [Modeling walkthrough](Wyatt%20walkthrough.md)

The neutral Blender source contains the rig and packed maps. The [replay script](../../../Tools/Art/CharacterRefinement/wyatt_reel.py) creates a separate scene with the glasses visible, the expression and gaze keys, the head movement, markers, lights and camera. It uses [pose values](../../../Tools/Art/CharacterRefinement/wyatt_poses.json) and [frame timings](../../../Tools/Art/CharacterRefinement/wyatt_timing.json). No external image generation, Unreal installation or old review folder is needed to play the performance.

## Make an editable copy

Use Blender 5.2.3 and the LFS source file. Run from the repository root. The script refuses to overwrite a file or key over an assigned source action. Choose a fresh `OUT` for another take.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
MODEL="Art Source/Character Art/Faulty Wiring/Studio/Wyatt.blend"
TOOL=Tools/Art/CharacterRefinement
OUT="$PWD/Saved/WyattReplay"
"$BLENDER" -b "$MODEL" --python-exit-code 1 -P "$TOOL/wyatt_reel.py" -- \
  --output "$OUT/Replay.blend"
```

Open `Replay.blend` and press Space. Jump to frame 53 for the wink or 252 for the preferred smile. F12 renders the lit version. Blender’s solid viewport is useful for scrubbing and doesn’t show the complete material response.

| Frame | Pose | Frame | Pose | Frame | Pose |
| ---: | --- | ---: | --- | ---: | --- |
| 1 | Neutral | 77 | Bashful | 176 | Hurt |
| 22 | Welcome | 103 | Surprised | 201 | Tender |
| 42 | Flirty | 132 | Skeptical | 222 | Laugh |
| 53 | Wink | 155 | Annoyed | 252 | Full smile |

The final keys at 288 restore neutral. The earlier twelve-tile concept exercise also included Flustered, Jealous and Apology. Those remain in the pose file. The finished reel has twelve markers including neutral and uses a different selection.

## How the rig is controlled

Select `Wyatt`. The shape keys are under Object Data Properties. Left and right refer to the character. Reset unlisted expression controls and gaze to zero before testing a single preset. Keep the driven lid arcs, blink compensation, eye rotation and follower keys connected.

| Input | Purpose |
| --- | --- |
| `eyeBlinkLeft/Right`, `eyeWideLeft/Right`, `eyeSquintLeft/Right` | Closure, opening and tightening. Blink 0 is open and 1 is shut. |
| `browInnerUpLeft/Right`, `browOuterUpLeft/Right`, `browDownLeft/Right` | Inner lift, outer lift and compression. |
| `mouthSmileLeft/Right`, `mouthFrownLeft/Right` | Raise or lower each corner independently. |
| `mouthSmileTeeth` | Reveal the upper teeth with the bite closed. Set to 1 and keep `jawOpen` at 0 for the test smile. |
| `jawOpen`, `mouthWide`, `mouthFunnel`, `mouthPucker`, `mouthPress`, `mouthF` | Opening, width, rounded mouth, purse, closure and labiodental articulation. |
| Object custom properties `Gaze X`, `Gaze Z` | Degrees, positive toward Wyatt’s left and up. Tested within ±12° and ±8° respectively. |

**From presets to performance.** The script keys every public expression channel at each face cue. It multiplies by the cue’s strength, applies explicit overrides and resets unlisted channels. Gaze has a separate track so an eye shift can lead a head turn. Head keys are `[frame, yaw, pitch, roll]` in degrees. The script converts those angles into local rest axes with quaternions and splits the rotation 84% to `head` and 16% to `neck_02`. Auto-clamped Bézier handles ease the transitions. The blink at 4–11 closes in three frames and releases in four. Frames 222–237 vary the jaw twice during the laugh, followed by the held closed-teeth smile.

For another rig, map control names and ranges, bone axes and rotation allocation before adapting timing. Keep a preset separate from its head and gaze timing so the same expression can be used in different shots.

## Render and encode

For a quick still, run just the first command. The second renders the full 288-frame sequence. Use an empty frame directory for a new take.

```sh
"$BLENDER" -b "$OUT/Replay.blend" -o "$OUT/Frames/####" -f 252
"$BLENDER" -b "$OUT/Replay.blend" -o "$OUT/Frames/####" -a
```

The delivered shot used Cycles on Apple Metal, 960 × 960 at 24 fps, five samples, denoising, a fixed seed, five total bounces and two each for diffuse and glossy bounces. The orthographic camera aimed at `(0, -4, 162.32)` with a 27.6 cm span. The [studio setup](../../../Tools/Art/CharacterRefinement/studio.py) reproduces the three suns, Standard view transform and warm neutral world. Choose a supported device locally. Small render differences between devices are possible.

The original environment used the FFmpeg binary provided by `imageio-ffmpeg`. With FFmpeg and libx264 on PATH, run the following from the same shell. Alternatively set `FFMPEG` to the path printed by `python3 -c 'import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())'` in an environment containing that package.

```sh
FFMPEG="${FFMPEG:-ffmpeg}"
"$FFMPEG" -n -framerate 24 -start_number 1 -i "$OUT/Frames/%04d.jpg" \
  -frames:v 288 -an -c:v libx264 -preset slow -crf 15 \
  -vf 'scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p' \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart \
  "$OUT/Wyatt-Expressions.mp4"
"$FFMPEG" -v error -xerror -i "$OUT/Wyatt-Expressions.mp4" -f null -
```

## What was verified

We reopened the recreated scene and compared 117 sampled values per frame with the original performance across all 288 frames. They matched exactly. The comparison included shape-key values on the meshes, gaze and the two animated bone quaternions. Frame 252 was rendered again as a visual check. The archived MP4 is the original full render. Running the encoding command on the original JPEG sequence reproduced all 288 decoded frames exactly.

For the original take, Blender evaluated drivers and geometry on every frame. Body, eyes, lids, oral pieces, lashes, hair and glasses were checked in their posed positions for the relevant contacts. After encoding, OpenCV decoded all 288 frames and compared each with the corresponding JPEG. We checked 960 × 960, 24 fps, 12 seconds, ordering and return to neutral. FFmpeg also decoded the file with errors treated as fatal. Rendering a new action calls for another review, especially at interpolated frames.
