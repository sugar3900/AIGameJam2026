# Wyatt speech experiment

[Watch Shy Sparky perform the two lines](../../Attachments/Wyatt/Speech/ShySparky/Wyatt.mp4) · [Hear his three-line audition](../../Attachments/Wyatt/Speech/Wyatt-mousy.wav)

**Shy Sparky is Wyatt's selected voice.** Gemini 3.8 Flash TTS uses the custom voice `voice_ouo06sip3bob`. The player has just called Wyatt electric. He tries to flirt back, then worries he might actually be a fire hazard.

The first recording is the exact “Electric? Me?” take from the audition. The second continues the scene with the same voice. The two source WAVs sit next to the movie. Their JSON files preserve the acting notes, playback gain in dB and phrase boundaries. Each boundary records start and end in seconds followed by the first word index and exclusive end index. This keeps the pauses and breaths out of the phoneme search without trimming them from playback.

## Direction

Wyatt knows what he's doing. What scares him is disagreeing with someone he likes. Let his sentences lift when he's checking her reaction. When he finds his footing, let them land.

- **Act 1, `v1_flirt[1]`.** He really is trying to explain what the compliment did to his wiring. Let the smile catch him halfway through.
- **Act 3, `v3_ask[0]`.** Asking her to reconsider is hard. Listing the parts is easy. Let the words run together a little once he gets to “new copper”.
- **Act 3, `v3_ask[4]`.** The apology starts by habit. The “no” is directed at himself. Give the second “That's what I think” a gentle downward finish at the same volume.

## Custom voices

[Shy Sparky](../../Attachments/Wyatt/Speech/Wyatt-mousy.wav) is the lighter, mousier direction. Listen for the lift on “Me?” and how he catches the apology before the quiet “no”. [Wollongong](../../Attachments/Wyatt/Speech/Wyatt-custom.wav) is the warmer baritone alternative. Both use the same three dialogue lines as the library auditions and are matched to −23 LUFS integrated.

These original voices were created from text using [Gemini Voice Design](https://ai.google.dev/gemini-api/docs/voice-design). The IDs belong to the Gemini project that created them. Recreating a voice from its description can produce a different sound.

**Wyatt Doyle - Shy Sparky** (`voice_ouo06sip3bob`)

> A shy, slightly mousy 26-year-old male apprentice electrician from Wollongong, with a natural everyday Australian accent from coastal New South Wales and a light, soft, higher-set tenor, a little reedy and sweet. His words tumble out in small, quick, precise runs with a delicate upward catch when he's unsure of himself, like he's hoping he isn't interrupting.

**Wyatt Doyle - Wollongong** (`voice_71yqij78mnsk`)

> A 26-year-old apprentice electrician from Wollongong with a natural, everyday Australian accent from coastal New South Wales, a warm youthful baritone and a little soft grain low in his voice. He speaks gently at arm’s length, with a quick bright lift when an idea excites him and a shy smile that slips into his vowels.

## Earlier auditions

The [Algieba movie](../../Attachments/Wyatt/Speech/Wyatt.mp4), [casting brief](../../Attachments/Wyatt/Speech/Casting.wav) and [directed read](../../Attachments/Wyatt/Speech/Directed.wav) document the first experiment. The Australian library auditions were [en-au-training-8](../../Attachments/Wyatt/Speech/Wyatt-en-au-training-8.wav) and [en-au-training-5](../../Attachments/Wyatt/Speech/Wyatt-en-au-training-5.wav).

## Reproduce from the project root

Use the neutral Studio rig, Blender 5.2 and uv. The default run uses the two selected recordings and needs no API key. For other voices or a separate baseline, add `--voice` or `--baseline` and use `--generate` with `GEMINI_API_KEY` to request missing recordings. Those requests can incur charges.

```sh
uv run Tools/Audio/wyatt_speech.py
/Applications/Blender.app/Contents/MacOS/Blender -b \
  'Art Source/Character Art/Faulty Wiring/Studio/Wyatt.blend' \
  --python-exit-code 1 --python Tools/Art/CharacterRefinement/wyatt_speech_reel.py \
  -- Saved/WyattSpeech/voice_ouo06sip3bob/clear
uv run Tools/Audio/wyatt_speech.py --encode
```

The movie is written to `Saved/WyattSpeech/voice_ouo06sip3bob/clear/Wyatt.mp4`. Choose a different prebuilt voice with `--voice` and change the Blender folder to match. For a baseline movie use the `baseline` folder and pass `--baseline` when encoding. Re-render after changing a recording.

## Review in Blender

For interactive playback, omit `-b` and append `--preview` to the Blender command. Press Space in the viewport to play the timeline with the recording. The script keyframes the existing face controls and adds head and gaze animation and a sound strip. Use Save As if you want a separate editable file. Closing without saving leaves the neutral source intact.

## Animation boundaries

PocketSphinx aligns the known English text to a 16 kHz copy of each line. In `timing.json`, phone times are local to each original 24 kHz WAV. Add the line's start time for movie time. The aligner uses a US English dictionary, so timings for Australian vowels are approximate.

The Blender script maps phones to six mouth controls with 35 ms of anticipation. It keeps the smile and frown corners from Wyatt's expression library, suppresses the toothy smile for lip closure, and keys head turns, gaze and blinks around words. The acting beats are specific to this scene. The script renders in memory without saving the source blend.

## In-game performance

[Watch the updated lip and tooth shading](../../Attachments/Wyatt/Speech/ShySparky/Mouth.mp4) · [Earlier gameplay review](../../Attachments/Wyatt/Speech/ShySparky/Gameplay.mp4) · [Earlier face crop](../../Attachments/Wyatt/Speech/ShySparky/Face.mp4)

The updated clip repeats the first two spoken lines after the glasses push. Compare the final consonant in “Electric?” near 5.9 seconds, the rounded “Oh” near 7.9 seconds and the held smile near 12.6 seconds. The lip crease follows the corrected UVs. The enamel darkens as the opening narrows, including after the speech layer fades.

The clip predates the smile correction. These Unreal close-ups show the same closed smile under identical lighting. On the left side of the image, the raised corner now follows the painted shadow in a single upward curve. [See the expression on Wyatt’s face](../../Attachments/Wyatt/Speech/ShySparky/SmileFace.png).

| Before the cheek correction | In-game smile with the crease aligned |
| --- | --- |
| ![Second crease above the lip corner](../../Attachments/Wyatt/Speech/ShySparky/SmileBefore.png) | ![Single crease at the lip corner](../../Attachments/Wyatt/Speech/ShySparky/Smile.png) |

These excerpts use the living room dialogue camera, character lighting, idle and audio mix from the Mac editor in game mode. The review jumps directly to the chosen lines during a first-week encounter. The week and relationship meters belong to that test session. The close-up crops the same frames. Both versions use the game audio with a uniform gain boost and short fades at edit points.

The [earlier Act 4 study](../../Attachments/Wyatt/Speech/ShySparky/Acting.mp4) uses the face weights sampled from Unreal at 24 fps and rendered on the neutral Blender rig with the mastered recordings. It isolates the face from body idle, camera movement and game lighting.

Wyatt starts “Love” with a shy glance. At 2.43 seconds “sorry” draws his eyes aside and down. The in-game version uses a small, uneven smile here. The broad apologetic grin still works for his comic excuses. On “no” at 4.44 he sets his brows and holds eye contact through the pause. The second “love” at 7.63 is a choice. His face softens as he says it. In the electrical emergency, the same apologetic reflex lasts less than half a second before he insists on “no” again.

The [acting cues](../../../Art%20Source/Audio/Auditions/Wyatt/Acting.json) cover 208 of his 229 on-screen lines. Each pair names a word and the expression that should land on it. `@` sets the opening pose. `love#2` means the second occurrence. The other 21 reactions hold the scene's existing pose. All 229 have mouth motion. The four epilogue lines use audio alone.

The voice subsystem reports playback time for the current clip only. While it plays, the face samples six mouth controls at 50 Hz with interpolation. Blinks, gaze, cheek and brow motion stay independent. Rounded sounds ease the corners inward. A broad smile moves to the corners so the lips can close. The last emotion holds for a slow reader. Skipping drops articulation, and returning from an aside uses the original listening or hold cue without replaying speech.

### What to check after changing the performance

- Check “Electric? Me?” after the glasses push. The hand should be down, the lips should seal for M and the eyes should widen. The pause should stay quiet.
- Listen to the repeated “remember” in the chicken shop line. The smile grows on the second one. In the newspaper scene keep the eyes down on “me” and give the last words space.
- Watch the confession from a cold start. A stale mixer report during startup can skip straight to “no”. The player now discards impossible forward jumps.
- The Mac real-time mixer test used the waveform of two warning lines to locate the audio inside Unreal's master mix and compared that position with the playback callback. On the first line the difference fell from about 210 ms to 8 ms with inline loading. The import script sets `ForceInline` on each of Wyatt's short waves and leaves the project codec intact. The voice subsystem loads the requested asset on demand. Recheck timing on the target device after cooking.

## Rebuild the game tracks

From the project root, run the offline bake after changing a selection or acting cue.

```sh
uv run --python 3.12 Tools/Audio/wyatt_vo.py
```

The bake checks each chosen file and script line, masters at 24 kHz without trimming, and writes the WAVs, VO manifest and `Content/ICanFixHim/Data/Speech/wyatt.json`. It reuses the local alignment cache under `Saved/WyattSpeech/Alignment`. Delete that cache to force fresh alignment after changing the algorithm. The phone search retries at higher frame rates and splits on pauses. If a short word disappears in isolation it spaces dictionary phones within the word boundaries from the larger phrase. Always check timing by ear after a pickup.

After audio changes, use the Unreal commandlet to import only Wyatt’s WAVs. Expression-only changes need no sound import. Recreate Wyatt in a fresh play session to reload his face data.

```sh
FIXHIM_VO_VOICE=wyatt "/Users/Shared/Epic Games/UE_5.8/Engine/Binaries/Mac/UnrealEditor-Cmd" \
  "$PWD/ICanFixHim.uproject" -unattended -nullrhi -nop4 -NoSound \
  -run=pythonscript -script="$PWD/Tools/Editor/import_vo.py"
```

Run `Automation RunTests FixHim.Character.Wyatt` in the editor console to check wave durations, rig bindings, articulation across pauses, expression changes and interruption.
