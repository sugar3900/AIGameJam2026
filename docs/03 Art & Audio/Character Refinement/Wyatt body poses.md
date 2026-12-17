---
tags: [art, characters, animation, wyatt]
status: implemented
---
# Wyatt’s dialogue poses

[Animation plan](Wyatt%20animation%20plan.md) · [Pose definitions](../../../Tools/Art/CharacterRefinement/wyatt_body_poses.py) · [Body timings](../../../Tools/Art/CharacterRefinement/wyatt_acting.json) · [Gaze timings](../../../Tools/Art/CharacterRefinement/wyatt_attention.json) · [Game data](../../../Content/ICanFixHim/Data/Gestures/wyatt.json)

Wyatt uses 34 main poses, 31 variations, two guides for the hands and eight ways to stand at rest. They use the original dialogue skeleton. The lower body keeps its weight shift, the chest keeps breathing and speech still drives the mouth.

[Open the full pose sheet](../../Attachments/Wyatt/Acting/Poses.jpg). The numbers are frame markers in the editable Blender copy. Each image is an isolated pose in the game camera with a representative expression and eye direction. Use normal dialogue playback to judge the timing and how much of each hand clears the text box.

![Wyatt in the dialogue camera, rest and 34 main poses](../../Attachments/Wyatt/Acting/Poses.jpg)

## Give the thought room

Choose how Wyatt will wait for a reply before adding gestures. Keep that posture across a change of speaker if the thought continues. Pick the word, object or touch that needs his hands. Give the movement time to resolve, then let his eyes, expression and voice do the remaining work. A reading pause can last indefinitely. Never schedule a repeating shrug or fidget to fill it.

The [rest study](../../Attachments/Wyatt/Acting/Rests.jpg) keeps the camera, listening expression and gaze constant so the change of attitude comes from his body. The numbers are Blender markers. The seven variations pictured share the neutral stance’s low hands. The later [sleeve study](Wyatt%20effect%20guides.md#sleeve-expression-guides) adds a variation with the chin lifted.

![Wyatt at rest in the dialogue camera](../../Attachments/Wyatt/Acting/Rests.jpg)

| Marker | Stance | How it reads |
| ---: | --- | --- |
| 1 | `Rest` | Neutral, fingers clear of the coat. Start and end both glasses clips here. |
| 681 | `RestAttentive` | Weight slightly forward, one shoulder leading as he listens. |
| 691 | `RestShy` | Chin down and a shoulder up, as if he might take it back. |
| 701 | `RestGuarded` | He turns one side away while keeping eye contact. |
| 711 | `RestHeavy` | Elbows hang, ribs fold. Let the silence after the newspaper linger. |
| 721 | `RestSteady` | Low, square shoulders and a level chin after he stands his ground. |
| 731 | `RestWarm` | He closes a little of the distance with an open chest. |
| 741 | `RestEasy` | The shoulders loosen and the weight shifts off centre after the repair. |
| 751 | `RestCaught` | Hold one shoulder up and meet the player’s eyes through both narration cards after the fire. |

Try these transfers on another character.

- **One accent.** In `v1` line 4, he listens through frame 34, brings one hand to his chest on his name at 92 and settles shyly by 159. The glance away and back carries the end of the joke.
- **One action across lines.** In `v3_hold` lines 0–3, keep the offered wrist in place while he notices the touch, waits, looks up and finally lets go. A second offer would interrupt the contact.
- **One echo across visits.** Compare `RecallHand` in `v3_gary` line 3 and `v4_storm` line 3. He remembers what he held, then recognizes the cord. In `v4_fix` line 1 he directs the repair with a low point and lets the hand drop.

## Where to look in the story

This guide uses **zero-based** line indices, including stage directions. The body track covers 390 of 404 lines in 120 of 123 nodes, including all 229 Wyatt voice takes and 21 player lines. Of the spoken lines, 86 use resting stances alone. Of 686 authored keys, 342 are rests. The exporter adds 256 timing holds for 942 keys in game. The gaze track gives 284 lines their own timing. On 265 of those he looks away from the player at least once.

Check the choice screens in sequence. On the first visit Wyatt introduces himself shyly, draws back when he claims to love doing the minimum and leans forward to find out if Rosie will move the dehumidifier. On the second visit he stays warm when he asks about her week. If she mentions flirting, he turns to the lamp and waits defensively. The same person can wait for very different answers.

![Wyatt waiting for the player after eight different lines](../../Attachments/Wyatt/Acting/Choices.jpg)

These are crops from the dialogue camera about 1.5 seconds into the wait. The facial performance and room lighting are live. Of 27 decisions, 25 end in one of the original seven emotional rests. Two keep a stronger silhouette with the hands down. In `v3_ask` he stands firm after finally asking for a proper repair. In `v3_house` he leans in to ask a personal question.

| Visit | Body cues | Voiced | Gaze cues | What changes |
| --- | ---: | ---: | ---: | --- |
| 1 | 86 | 53 | 71 | A nervous explanation, the shoulders folding in at the schedule, an offered hand and the sudden withdrawal |
| 2 | 82 | 48 | 67 | The fuse handoff, a demonstration of the breaker and the moment he catches himself talking too fast |
| 3 | 114 | 63 | 79 | The small print, surprise when the player holds on, the plea for a proper repair |
| 4 | 104 | 61 | 65 | Stop and release, the steady hands, relief, a laugh and the friendship goodbye |
| Returns | 4 | 4 | 2 | Acknowledgement without bringing him back on screen after a departure |

The other 14 lines are stage directions. Two use the dedicated glasses clips, four describe other glasses gestures, seven are departures or aftermath and one is the “Wyatt will remember” message. Physical props, staged kisses, travelling and floor poses, glasses removal and new effects have separate requirements in the [scene plan](Wyatt%20animation%20plan.md#production-order). A handoff here gives the performer a grip and a trajectory. The fuse itself is still described by the text.

## Compare the silhouette first

Use a [neutral in-game view](../../Attachments/Wyatt/Acting/Wyatt.png) at dialogue distance as the only image input to Gemini Nano Banana 3. Ask for four front views per sheet. Pick the clearest silhouette and request a second pass with specific corrections before posing. For effects such as [the fingertip spark](Wyatt%20effect%20guides.md#fingertips), also study the light and contact. Save the exact prompt beside each result. Check the direction of the sternum, the angle between the shoulders, the negative space around the hands, then wrist rotation and finger placement. Resolve inconsistent anatomy against Wyatt’s original mesh. The concepts guide blocking and expression. All game images come from the rig.

| Study | Left to right | What to carry into the rig |
| --- | --- | --- |
| [The cord](../../Attachments/Wyatt/Acting/Stop.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Stop.txt) | Alarm, Stop, Steady, Relief | Follow the plug with the eyes, thrust one open palm, lower it in two stages, exhale. |
| [Conversation](../../Attachments/Wyatt/Acting/Conversation.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Conversation.txt) | Apology, Explain, Catch, Touched | Open the palms unevenly. Interrupt the explanation by drawing both hands in. Finish with one hand flat over the heart. |
| [Explaining](../../Attachments/Wyatt/Acting/Logic.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Logic.txt) | Reason, Measure, Present, Defend | Isolate the index finger. Leave a readable gap between the measuring hands and keep the bottom palm above the HUD. |
| [Contact](../../Attachments/Wyatt/Acting/Contact.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Contact.txt) | Offer, PullBack, Handoff, Fidget | Extend the hand towards the player. Use a pinch over a supporting palm for the fuse and a rolling fingertip contact for the fidget. |
| [Listening](../../Attachments/Wyatt/Acting/Listening.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Listening.txt) | Listen, Dip, Shrink, Bright | Keep the changes readable at the collar. Let both shoulders rise when he shrinks and let the chest open when he brightens. |
| [Memory](../../Attachments/Wyatt/Acting/Memory.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Memory.txt) | Breathe, Read, Turn, Still | Shift the eyes across the paper before following with the chin. Give the pause after the headline room to play. |
| [Intimacy](../../Attachments/Wyatt/Acting/Intimacy.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Intimacy.txt) | Confide, Flinch, Shy, Lean | Offset the ribs from the hips. Clear the opposite sleeve on the way into the shy grip. |
| [The repair](../../Attachments/Wyatt/Acting/Decision.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Decision.txt) | Plead, Hands, Laugh, Thumb | Ask with an open palm, then inspect both hands. The laugh starts in the chest. Curl the fingers before raising the thumb. |
| [Resolve](../../Attachments/Wyatt/Acting/Resolve.jpg) · [Prompt](../../Attachments/Wyatt/Acting/Resolve.txt) | Wonder, Firm, Laugh, Thumb | Let one hand fall during inspection. Check a second interpretation of the laugh and goodbye against the existing silhouette. |

## Author on the original rig

1. Follow the [glasses walkthrough](Wyatt%20walkthrough.md#13-animate-the-glasses-push) to sample the actual dialogue idle into `SourceArt/Generated/Wyatt/idle.json`. Work from the version of Wyatt that matches the current game skeleton.
2. Add a `Pose` in [wyatt_body_poses.py](../../../Tools/Art/CharacterRefinement/wyatt_body_poses.py). Give the chest and head their own final angles. Use the lower spine curve to shift weight while keeping the feet planted. Elevate and roll the two clavicles separately.
3. Specify each active wrist in centimetres, a finger direction, palm normal, grip and elbow pole. Enter both hands as right hands. The solver reflects the left one. Use `Low` for a free arm. Adjust the pole before adding wrist rotation. The [solver](../../../Tools/Art/CharacterRefinement/wyatt_acting.py) uses the original bone lengths, limits side bend separately from flexion and shares forearm roll between the twist joints.
4. Shape each grip at the metacarpals and the three joints per finger. Curl the ring and little fingers independently. Give the thumb a direction and opposition at each segment. Check the thumb web, knuckle folds and fingertip spacing from the side as well as the game camera.
5. For a secondary beat, copy the main pose and alter only the parts doing work. `WatchReach` keeps the palm still while he looks down. `LaughOut` moves ribs and shoulders under the hands. If a direct blend crosses a sleeve, author a guide in `GUIDES` and connect it with `VIA`. Its influence vanishes at both endpoints.
6. Key the two JSON files by dialogue node and **zero-based line**, including narration and player speech. Body triples are arrival frame at 30 fps, pose and amount. An amount of 1 lands on the authored pose. Repeating a pose holds it. The exporter adds holds before long transitions so the hand can arrive on the word. Compare with the exact take in [Speech](../../../Content/ICanFixHim/Data/Speech/wyatt.json).

## Give the eyes a reason to move

A gaze pair is the arrival frame and target name. `Player` tracks the game camera. A joint name follows a live finger. A three-number array is an Unreal mesh-space point in centimetres. The eyes change direction over at most five frames. Give the chin time to follow on longer looks. The facial rig allows 12 degrees horizontally and 8 vertically, so bring the detail into his eyeline when needed. Return to `Player` before a choice. An unmarked line eases back to the camera.

For `v4_house` line 1, compare frames 5, 51 and 122. The eyes shift from the right hand to the left and back as the hands trade height. For `v3_paper` line 1, compare frames 7, 38 and 70 as his eyes follow the first word, the end of the line and the smaller print below. The hand and page examples need different targets. Reusing a world point would cause the eyes to miss when the character moves.

## Playback and interruptions

[Unreal playback](../../../Source/ICanFixHim/World/FixHimActing.cpp) advances at 30 authored frames per second. It waits for speech onset, smooths the audio mixer’s uneven block reports against elapsed time and resynchronizes if the difference exceeds three frames. Without a voice clock it uses elapsed time directly.

- **Keep the idle alive.** The 54 joints use offsets from one sampled frame of the idle. At rest the arms retain 72% of the live idle rotation beneath the pose. Contacts pin those joints to the reference. The spine keeps breathing throughout. The neck and head use 48% of the current pin weight.
- **Stagger the arrival.** The spine leads. The clavicle, upper arm, elbow, wrist and fingers follow by 0.5, 1.2, 2.3, 3.2 and 4.2 frames. The left side trails by another 0.8 and the chin by 0.9. The delays apply across adjacent keys. Fast reactions compress the overlap. The final fingertip can settle up to five frames after the written key.
- **Let the player interrupt.** Sample two frames ahead on the outgoing path and ease that remaining movement over six frames. This keeps fingers from overshooting a grip. When both lines are settling into rests, carry up to six frames of travel over 18 frames so the wrists can keep falling. The release continues while the next voice loads. An early click that misses a preparation can extend a short entry to 18 frames, subject to the next key. A matching silent hold can finish on the existing timing.
- **Clear the sleeve once.** A guide lifts the wrist over the opposite arm when the hands meet or separate. At eased progress `w` its influence is `4w(1 − w)`. If the player clicks midway, the wrist is already clear. Apply only the remaining fraction `(1 − 2w)²` of the guide to the next movement. Otherwise the hand can lift again as it falls.
- **Finish once.** Topic returns restore the final stance over 29 frames and the last gaze over six. Lines without a track relax to neutral over 33 frames. The two glasses clips own contact and eye direction during their fades.

## Replay the first minute

Use a fresh test save in the editor or a development build. Meet Wyatt in the living room and wait at the first introduction card until it accepts a click. Run the following as a single console command. It chooses the first flirt response and stops for the next decision.

```text
FixHimScript "FixHimAdvance 1;wait 4.15;FixHimAdvance 1;wait 3.55;FixHimAdvance 1;wait 6.45;FixHimAdvance 1;wait 2.3;FixHimAdvance 1;wait 7.2;FixHimChoose 1;wait 5.7;FixHimAdvance 1;wait 8;FixHimAdvance 1;wait 8.2;FixHimAdvance 1;wait 2;FixHimAdvance 1;wait 6.25;FixHimAdvance 1;wait 12.95;FixHimAdvance 1"
```

Watch once at normal speed with the sound on. His hand should reach his chest on his name, the spark should interrupt the glasses adjustment, and the explanation should finish with both hands down. Leave the choice open through at least one full breath. Now watch the same take muted. If the hands keep spelling out every phrase, remove a gesture or carry the previous stance through the next line.

Repeat with `wait 1.39` in place of the `wait 5.7` after `FixHimChoose 1`. This advances while his hand is coming up. The wrist should keep rising briefly, turn and fall as he speaks. There should be no spark. At 30 fps the click lands about 42 frames into the reach.

To isolate a hitch, match the camera, dialogue advances and voice between takes. Follow the higher wrist to see how often a hand comes up. Follow the faster wrist to spot abrupt changes in speed. Check both sides of a click and the first few frames while the mixer starts. A moving hand that stops for a frame and resumes in the same direction needs a continuous release. A deliberate recoil needs a clear cause on screen. Inspect the brow, chin and fingers separately before retiming the whole body.

## Export and verify

Run from the project root. The first command writes the runtime JSON. The optional `--action` flag also saves `SourceArt/Generated/Wyatt/Acting.blend` with 76 named markers ten frames apart. The Blender action steps between poses for inspection. Gameplay reads the timings in JSON.

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
model="Art Source/Character Art/Faulty Wiring/Studio/Wyatt.blend"
tools=Tools/Art/CharacterRefinement
"$blender" -b "$model" --python-exit-code 1 -P "$tools/wyatt_acting.py" -- --action
"$blender" -b "$model" --python-exit-code 1 -P "$tools/wyatt_check_acting.py" -- --skips
python3 Tools/validate_dialogue.py
```

The exporter reflects Y and stores local quaternion offsets in Unreal XYZW order relative to the first idle sample. It checks voice coverage, key order, take lengths, gaze targets and separate ownership of glasses lines. The generated file goes into the staged Data directory. The export leaves the shared model, face shapes, dialogue and audio alone.

The [Blender check](../../../Tools/Art/CharacterRefinement/wyatt_check_acting.py) samples exported blends against the moving idle using the original skin weights. It checks each hand against the opposite hand and arm, then hands and forearms against the jacket and torso. It covers choices, inline topics and returns. The optional `--skips` pass advances at 33% and 65% of movements and on each key. It also checks a two-frame voice delay and grip releases at eight points in the breathing cycle. At four points in the cycle it advances on every interior frame of both glasses clips, including a second click during the quiet inspection. Failures include a route and first frame to reproduce. Review finger creases, adjacent seams, fingertip contact with the bridge and the full camera view separately.

Check all nine rests through a full idle cycle and both glasses clips from entry to release. In `v1_fusebox` line 3, choose the cupboard as the hand reaches the sleeve at frame 78. Check the left hand against the coat tails as it drops. In `v1_aside_dan` line 1, advance at frame 121. Watch the fingers settle together without crossing. In `v1_what` line 2, open the theories topic and return. He should resume the held thought without repeating his explanation.

Run `Automation RunTests FixHim.Character.Wyatt` in the editor. The prefix includes [body and gaze tests](../../../Source/ICanFixHim/Tests/FixHimActingTest.cpp) and the face and glasses checks. Then replay these moments with the HUD visible.

- Enter `v4_no` from `v4_plug`, `v4_sayit` and `v4_whatwould`. After the preparatory brace, the stop is keyed at frame 10 of the 0.91-second word. The fingers follow and the palm settles into its hold at 23. It stays up through the flash, then lowers on the next spoken line. Try advancing before the brace as well.
- Check the lower palm during `v2_push`, the reach during `v3_hold`, the sleeve grip in `v4_bossy` and the thumb silhouette in `v4_fs`. Watch each entry and exit at half speed.
- Enter `v4_fix` from all three replies. From `v4_down` and `v4_shout` he should hold his stance until he points. From `v4_bossy`, advance around frame 97 on line 1. The left fingertips should pass clear of the hem as the right hand lets go of the sleeve. Repeat near frames 104–106. Watch the right wrist continue down without a second lift.
- Advance from `v4_more` line 0 to 1 around frame 74. His arm should continue dropping out of the laugh without freezing during voice startup or beginning a second descent.
- Advance in and out of the two glasses clips. Leave the conversation and enter again. Check that a previous grip, glance or pending spark never appears on the next line.

## Verification of the revised timing

The Unreal review covered all 404 lines, including 229 voice takes, at regular and accelerated reading speeds. To cover mutually exclusive replies, the captures included scenes staged in the Week 1 living room. The first meeting also ran continuously with the usual player inputs.

- During 27 decision waits, the hands stayed low for at least 8.6 seconds after settling. His breathing cycled at least once during every wait. No gesture replayed.
- The faster pass included 281 advances within dialogue nodes. In 192 cases the next line started before the previous movement or glance had time to settle. Frame checks found no one-frame wrist freezes. The sharp withdrawal at the lamp in `v1_end` line 1 is intentional and lands on the zap.
- The Unreal tests compared the release from a laugh and both interrupted glasses reaches at 30 and 120 Hz. A click before contact cancelled the spark and let the wrist finish its arc. Both Unreal tests for Wyatt passed.
- Before the sleeve expression pass, Blender checked 4,083 distinct movements and eight rests. The check sampled 310,493 frames, including 35,580 during glasses transitions. It found no intersections among the hand, arm and clothing pairs described above.

The [sleeve expression pass](Wyatt%20effect%20guides.md#comparing-the-expressions-in-unreal) added `RestCaught`. Only the two neck bones and the head changed in the baked sleeve action. The 77 other tracks stayed identical. Blender checked 12,616 frames of encounters and interruptions, plus 4,540 samples of the new hold and 21 opening transitions with early advances and delayed speech. No tested pairs intersected. The Unreal tests measured 0.178 cm and 0.131 cm between the posed finger and the two cuff marks.

Use the scene checks above when the writing, rig or voice timings change.
