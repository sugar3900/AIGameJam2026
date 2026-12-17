---
tags: [art, characters, animation, wyatt]
status: in progress
---
# Wyatt’s remaining dialogue animation

[Character direction](../../02%20Design/Characters/Wyatt.md) · [Dialogue](../../../Content/ICanFixHim/Data/Dialogue/wyatt.json) · [Rig and bake](Wyatt%20walkthrough.md#13-animate-the-glasses-push) · [Speech](Wyatt%20speech%20experiment.md)

**Start with the moment the spark fails to happen.** In the first flirt Wyatt pushes his glasses up, gets shocked and recoils. After the repair he makes the same move, waits, then examines his finger. The audience should know what he expected even with the sound off. That pair gives us a test for every later gesture. Can we recognize the same person at a different point in his story?

## Current performance

The script has 123 nodes and 404 lines. Every line has a facial cue. All 229 Wyatt lines have speech tracks. The other lines are 154 stage directions and 21 player lines. The [reusable pose pass](Wyatt%20body%20poses.md) covers 390 lines, with separate gaze timing on 284. Seven emotional rests carry thoughts across lines and choices. On 86 voice takes Wyatt settles or stays at rest without starting another gesture. The charged and quiet glasses pushes control their own contact and gaze. Keep the first flirt as the control take.

The [encounter clips](Wyatt%20walkthrough.md#15-animate-the-entrance-and-goodbye) add the landing, sleeve pats, wave and jump back to the panel, and a hand-over-heart farewell for the repaired endings. The sleeve fire plays on the first narration. Fingertip sparks follow the sheepish approach until the repair. [Blush](../../04%20Tech/Dialogue%20Format.md#look) is available to writers and gameplay independently of the facial pose.

Line numbers below count from **1** within each node, including narration and player speech. Runtime indices and voice keys count from 0. Preserve the dialogue, choices, voice takes and ability to advance at any time.

## First review cut

Use the existing dialogue camera, UI, apartment lighting and original 80-bone game skeleton. Show each beat at normal speed first. Keep one close-up for diagnosing contact and eye direction.

| Beat | Performance | What to look for |
| --- | --- | --- |
| Existing `v1_flirt` line 1 | Hair rises, glasses slide, finger lifts the bridge, spark at frame 69, recoil, one settle. | The original contact, blink, copper shading and sound survive the playback changes. |
| Implemented `v4_calm` line 2 | Reuse the reach and bridge contact. Ease the shoulders. Let his hand wait, then pull the finger into view. Eyes lead the chin down to the fingertip. Return to the player with a tiny puzzled smile. | No recoil, spark, zap, lifted hair or automatic fluster. The hesitation is visible between push and inspection. |
| Implemented `v4_no` lines 1–3 | On “NO” he plants his weight and stops the player with one open palm. Hold through the light change, then lower the hand deliberately. Keep his eyes on the player. | The first take lasts 0.91 seconds. The stop must read within that line. His posture stays firm through “No. Not sorry.” |

**Quiet push timing at 30 fps.** The glasses slip over frames 1–15. Reach by frame 30, lift through 42 and wait through 51. Inspect through 81 and finish the release by 111. Retime the existing solve and glasses slide together. Keep the finger clear of both eyes in the camera view. If the player advances to “I don't know what to do with my hands now,” let an inspection already in progress finish under speech. If they skip the approach, drop the pending contact. Never delay the next line.

**Approval test.** Play the two pushes silently in succession. Then play the entire `v4_house` → `v4_calm` → `v4_honest` branch with voice, followed by the alternate `v4_dan` branch. Wyatt should read as surprised by the quiet on the first branch and amused on the second. Check that the reach and gaze never leak between branches. Test all three approaches to `v4_no` and all three replies.

## Production order

Finish and review one group in gameplay before expanding it. A beat can use a held posture, a glance or a deliberate pause. Leave ordinary replies on the existing face and idle when a new movement would repeat the previous thought.

### 1. Reusable acting across the four visits

The [body pose library and timing guide](Wyatt%20body%20poses.md) covers the implemented upper-body pass, including the [rest study](../../Attachments/Wyatt/Acting/Rests.jpg), 34 main poses, 31 variations, gaze and interruption checks. The table also includes scene-specific targets that still need contact, props or lower-body motion.

| Script anchors | Direction | Reuse |
| --- | --- | --- |
| `v1` opening, `v1_fire`, `v1_schedule`, `v1_ask` | Catch his balance, notice the sleeve, pat twice, then look up apologetically. Save the stomp for the fire branch. Shrink at the schedule and open up when asked for his opinion. | Carry the shy rest through the second stage direction. Let the player speak before the single hand-to-chest accent on his name. |
| `v1_what`, `v1_assistant`, `v2_plan`, `v2_push`, `v3_house` | Let him explain with both hands, get ahead of himself, then notice how much space he is taking up. In `v2_push` the hands stop on line 4, before the apology. | Hold the explanation long enough to follow the wire with his eyes. Let the hands drop and his attention shift back to the player before he continues. |
| `v2_reward`, `v3_wall`, `v3_paper`, `v3_gary` | The first mention of Gary interrupts a small gesture. At the wall he freezes completely. Reading the newspaper, let his eyes track down to the small print. Hold still through “And then me.” | Let the elbows hang through the newspaper pause. Echo the gesture on “held the bit” when he recognizes the cord in the storm. |
| `v3_tellme`, `v3_likegary`, `v3_afford` → `v3_ask`, then `v3_end` | Gather breath, find the player’s eyes, risk asking for the proper repair. A faint tremor comes after he has said it. Let the later promise land without a retreat. | Use the same preparatory breath at different strengths. Keep a separate steady hold. |
| `v4_storm` → `v4_no`, `v4_down`, `v4_bossy`, `v4_shout` → `v4_fix`, `v4_house` | Look at the cord, commit to the stop, then play the reply as relief, embarrassment or a flinch he catches. After the repair, exhale and examine both quiet hands. | Keep the warning palm through the flash even on a fast click. Let him point down to the work, then settle into the easy rest after the fix. |

Use the neutral stance for transitions into the two glasses clips. Early Wyatt leans forward to listen, tucks his chin when embarrassed and draws a shoulder away when guarded. Grief weighs his elbows down. He squares up when he makes a decision. Warmth brings him closer and relief loosens his shoulders. Hold that attitude while the player reads a choice. Let the idle carry small movements between accents.

### 2. Glasses, hands and electrical tells

| Script anchors | Additional work |
| --- | --- |
| `v1_aside_dan` line 4, `v1_fusebox` line 3, `v3_question` line 2, `after_rs` line 2 | Build a small habitual adjustment, a quick rim zap and yelp, an unnecessary second tap with no second slide, and a relaxed adjustment. Reserve the full hair lift for explicit static beats. |
| `v1_end` lines 1–5, `v3_hold` lines 1–2, `v4_rf_no` line 1 | Repeat one reaching silhouette. First contact makes him recoil, the second turns from tension to a steady hand, the last is warm from the outset. Hold the first visit’s slipped glasses and raised hair through line 4. This zap comes from the fingertips, not the bridge. |
| `v1_flustered`, `v3`, `v3_kiss`, `v4_storm`, `v4_bossy`, `v4_dan` | Add a controllable fog layer and independent copper rim glow. The game export currently removes clear lenses. Test one lens for readability, sorting and correct visibility during the reveal before adding both. Fog can survive a line change. Clear it deliberately. |
| `v2_glasses`, `v3_person`, `v4_rs` | Test a detachable copy of the current frames with head and hand attachments. Match the world transform at each transfer. Squint while the glasses are off, wipe them too long after the newspaper, lose them during the final kiss. Restore them for the next appropriate scene. |

### 3. Bespoke scenes and endings

Block these early with simple proxies to confirm framing. Finish prop interaction only after the pose and silhouette work at dialogue distance.

- **Fuse box and lamp.** The door closes and reopens for the second goodbye in `v1_end`. Keep the panel in frame for that beat. The door presentation in `v1_fusebox` and the quiet lamp switch in `v4_choose` are separate prop work.
- **Tangled visit.** Hold a seated pose and a guided cord through `v2`, its topics and the three replies. Branch into a brush of hands and zap in `v2_untangle`, displaying the taped end in `v2_cords` or a failed hand lift followed by the shoulder nudge in `v2_ridiculous`. Resolve the cord by `v2_plan`. Use a separate floor pose in `v2_break` for the biscuit and knuckle push. Test crossed arms and elbow sparks in `v2_sparking`. Converge cleanly at `v2_week`.
- **Working together.** Block the cautious handoff in `v2_patch`, switch-to-switch exit in `v2_end`, pacing and sudden stop in `v3`, and winding cable around the elbow in `v3_question`. Test the sofa perch at `v4_honest` against both incoming branches. Use a weight shift in frame where a full step would lose Wyatt’s face.
- **Intimacy.** Start with the player’s viewpoint and an offscreen contact target. Compare the shy, charged `v3_kiss` with the easy `v4_rs` kiss. For `v4_rf_no` and `v4_rf_go`, distinguish a forehead goodbye from a single farewell kiss. Keep the face clear of the camera near plane. Decide on visible player hands only after reviewing that framing.
- **Six ending paths.** Check `v4_rs` → `v4_rs2`, `v4_rf_no`, `v4_rf_go`, `v4_fs`, `v4_call_kind` and `v4_call_grumpy` separately. Give the friendship goodbye a clear thumbs-up. Let the kind departure take a breath and the hurt departure end without an apology. Check all four post-ending entries for leftover props or effects.

## Branch review checklist

Use this during the route pass to cover the remaining nodes. Start each group with the performances above and add a new clip only when the action cannot be read with the existing poses, gaze and timing.

| Visit | Additional beats to stage | Keep the focus on the voice, face or environment |
| --- | --- | --- |
| 1 | Let him check for teeth in `v1_aside_wrong`. Lean in on `v1_aside_mystery`, study the label in `v1_dont`, then give the late nod in `v1_cupboard`. Direct his eyes to the socket in `v1_dehumidifier`. Exhale in `v1_move`. | Keep `v1_lights`, `v1_cute`, `v1_budget`, `v1_corners` and `v1_stay` small enough for the electrical jokes to land. Let the face carry `v1_aside_theories`, `v1_accent` and `v1_worry`. |
| 2 | Carry the cord pose through `v2_aside_song` and `v2_aside_towel`. Check hand placement on return from `v2_aside_grounding`. Reuse the explanation in `v2_cheap`. In `v2_busy` line 2, look to the box and back before the small glasses push. | Contrast the welcomes in `v2_cb_asked` and `v2_cb_grudge`. Keep reactions brief in `v2_aside_greige`, `v2_wouldyou`, `v2_alive`, `v2_flirty`, `v2_lamp`, `v2_cool`, `v2_sparky` and `v2_weird`. |
| 3 | Raise both hands defensively in `v3_cb_blackout`. Stop pacing in `v3_itsthe`, start to speak twice in `v3_fire` or watch the wall in `v3_leave`. Lift the chin on the chicken shop memory in `v3_wollongong`. Reuse the door setup for the written label in `v3_weirdos`. Stop moving at the radio in `v3_storm`. | Give `v3_budget` a failed laugh and `v3_realfix` a burst of relief. Let the face carry `v3_aside_toast`, `v3_aside_bother`, `v3_think`, `v3_fine`, `v3_notfine`, `v3_you`, `v3_business`, `v3_right`, `v3_pruitt` and `v3_rain`. |
| 4 | Start `v4` and `v4_love` in the same storm pose. Before the stop, hold eye contact in `v4_sayit`, hesitate in `v4_whatwould` or follow the plug in `v4_plug`. Let `v4_more` have a real shoulder laugh. | Return from `v4_aside_pruitt` and `v4_aside_switch` without a second stop. Keep the calm posture through `v4_feelings`, `v4_jealous`, `v4_blackout`, `v4_after`, `v4_proud` and `v4_took`. |
| Returns | Use a short acknowledgement in `today` and the quiet push in `after_rs`. | Leave Wyatt absent in `after_rf`, `after_fs` and `after_ff`. Let the light, labels or note carry the goodbye. |

## Playback and production notes

1. **Use the right playback path.** Keep dialogue postures in [the acting layer](../../../Source/ICanFixHim/World/FixHimActing.cpp). For a new contact clip, extend the gesture tag, [validator](../../../Tools/validate_dialogue.py), dialogue loader, asset warmup and [clip player](../../../Source/ICanFixHim/World/FixHimGesture.cpp) together. Preserve `PushGlasses`, `QuietPush` and the single-idle fallback for other characters. Confirm each new sequence loads in a packaged build.
2. **Give each action a clear owner.** The [face player](../../../Source/ICanFixHim/World/FixHimFace.cpp) currently adds the smile, blink suppression, flinch and bashful recovery using push frames. Restrict those to the charged push. Let speech keep control of the mouth. Briefly aim eyes and head at a finger, prop or player, then hand control back to camera gaze. Keep quiet pushes free of electrical effects.
3. **Handle reading speed and branches.** Use a short entrance, an optional held pose and a release for beats that span lines. Hold only through explicitly linked lines. A topic return restores the pose without replaying impact. Blend from the current pose on interruption. Clear pending events, prop overrides and eye targets on exit. Reconstruct the right posture on re-entry.
4. **Synchronize effects once.** Use voice playback time for spoken accents and authored contact frames for physical hits. Where a gesture takes over an inline zap, remove that duplicate sound and verify speech and expression bindings. Keep the spoken “NO” cue separate from the later power-up. Treat room-wide lighting changes as a separate design decision.
5. **Work from Wyatt’s mesh.** Start with the live camera and actual voice take. Before posing, generate and refine [Nano Banana 3 guides](Reference%20prompts.md) for the action and each new effect. Add a three-quarter view where a contact is obscured. Key the chosen pose on the existing Blender rig, isolate the moving parts, inspect the silhouette and contact, then bake and import. Reuse the original glasses solve, curl controls and normal checks.

## Done for each group

- Record an uncut dialogue branch with UI and sound, a silent read at normal speed and a close-up at half speed for contact. Check both apartment light states. Compare revisions at the same frame and camera.
- Inspect hands, gaze, lips, sleeves, glasses, feet and any attached prop. Check for sliding, intersections, detached curls and bright streaks at all three mesh detail levels. Verify contact on the posed surface as well as the bone markers.
- Run dialogue validation and extend `FixHim.Character.Wyatt` for each new behavior. Exercise normal playback, rapid advance before and after contact, choice holds, topic returns, interruption, exit and re-entry. Verify one sound per contact and no delayed effect after cancellation.
- Review the complete route with the player’s text visible. Remove any gesture that obscures a line, repeats a joke or makes Wyatt look impatient while the player reads. Leave a record of deliberately narrated actions and remaining bespoke shots.
