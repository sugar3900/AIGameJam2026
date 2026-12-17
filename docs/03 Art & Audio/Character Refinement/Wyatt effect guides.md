---
tags: [art, characters, animation, wyatt]
status: review
---
# Wyatt’s sleeve and spark guides

[Reference workflow](Reference%20prompts.md) · [Game animation](Wyatt%20walkthrough.md#15-animate-the-entrance-and-goodbye) · [Inputs, settings and image hashes](../../Attachments/Wyatt/Effects/studies.json)

These Nano Banana 3 studies followed the first Unreal implementation. They guided the second pass on the same character. Each section shows the original effect, the selected studies and fresh frames from Unreal. The comparisons use the game geometry and lighting. The guide art supplies placement and timing. The [glasses discharge](../../Attachments/Wyatt/shock-guide.jpg) had its own earlier guide. The [original finger study](../../Attachments/Wyatt/Acting/Contact.jpg) covered the pose and [explicitly omitted effects](../../Attachments/Wyatt/Acting/Contact.txt).

## Fingertips

![Two frames from the existing game, with a tall arc before and after contact](../../Attachments/Wyatt/Effects/Spark/Gameplay.jpg)

**First pass.** The long branch rises above the hands. When the fingertips overlap, it flashes up over the shirt a second time. At dialogue distance that obscures the moment they actually touch.

**Target.** Start with a thin, crooked blue-white thread as the gap closes. Let the nail edges catch its light. At contact, the line collapses to one point with two or three short flecks. End the flash there. Leave the fingers touching as the light fades.

![Nano Banana progression from approach through discharge to touch and release](../../Attachments/Wyatt/Effects/Spark/02-Snap.jpg)

| Study and prompt | Inputs in order | Decision |
| --- | --- | --- |
| [Three possibilities](../../Attachments/Wyatt/Effects/Spark/01-Choices.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Spark/01-Choices.txt) | [Before discharge](../../Attachments/Wyatt/Effects/Spark/Approach.png) | Keep the fine thread at left for the onset and the middle snap at the peak. The star at right reads as a sparkle. |
| [Contact timing](../../Attachments/Wyatt/Effects/Spark/02-Snap.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Spark/02-Snap.txt) | Before discharge, three possibilities | Follow the four light states. Retain the natural offset between Wyatt’s hands from the game. |
| [Camera check](../../Attachments/Wyatt/Effects/Spark/03-Dialogue.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Spark/03-Dialogue.txt) | Before discharge, contact timing | Reject the endpoint on the right of the picture. The thread hits his middle finger. |
| [Corrected endpoints](../../Attachments/Wyatt/Effects/Spark/04-Endpoints.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Spark/04-Endpoints.txt) | [Hand crop from the same frame](../../Attachments/Wyatt/Effects/Spark/Hands.png) | Use this diagonal from one index pad to the other. The prompt names the two highest visible fingernails and their pixel positions. Use the posed finger surfaces for actual attachment. |

### Fingertips in the revised game

| [Guide for the first thread](../../Attachments/Wyatt/Effects/Spark/04-Endpoints.jpg) | In Unreal |
| --- | --- |
| ![Fine filament between the nails](../../Attachments/Wyatt/Effects/Spark/04-Endpoints.jpg) | ![The first visible frame of the spark on the posed fingertips](../../Attachments/Wyatt/Effects/Spark/Refined.jpg) |

![Revised approach, brief arc, contact and three fading specks](../../Attachments/Wyatt/Effects/Spark/Timing.jpg)

Compare the tip positions in the [dialogue view](../../Attachments/Wyatt/Effects/Spark/Dialogue.jpg). The broad first pass hid a 2.5 cm gap in depth. Adjust the wrists and check the fingertip roll before attaching the arc. The first thread follows the steeper diagonal in the endpoint study. It brightens briefly as the fingers close. The last three specks leave one contact point.

Check the six approaches at normal speed and frame by frame. In the 30 fps game capture the pads came within 0.048 cm on all six. Advancing early skipped the discharge. Advancing during the arc cleared it on the next frame. Replaying the movement after the repair stayed quiet.

## Sleeve

![Four game frames showing the discovery, first pat, smoke and recovery](../../Attachments/Wyatt/Effects/Sleeve/Gameplay.jpg)

**First pass.** The flame fills most of the rolled cuff. The pale smoke spreads into a patch over the fold. The two pats already have distinct contact and release.

**Target.** Keep the fire small enough that the other hand can hide its base. Start it at one charred fleck just above the cream band. Wyatt sees it, pats it once, recoils when a smaller lick returns, then presses the same spot. Save the apologetic smile for the look back at the player.

![Nano Banana sleeve study showing a small flame, two pats and the last curl of smoke](../../Attachments/Wyatt/Effects/Sleeve/02-Pats.jpg)

| Study and prompt | Inputs in order | Decision |
| --- | --- | --- |
| [Three reactions](../../Attachments/Wyatt/Effects/Sleeve/01-Choices.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Sleeve/01-Choices.txt) | [Neutral Wyatt](../../Attachments/Wyatt/Effects/Sleeve/Neutral.png) | Take the glance from the left, the forward elbow from the middle and the embarrassed smile from the right. |
| [Two pats](../../Attachments/Wyatt/Effects/Sleeve/02-Pats.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Sleeve/02-Pats.txt) | Neutral Wyatt, three reactions | The rebound separates the pats. In the first contact drawing the hand sits high. Keep the game’s measured cuff contact. |
| [Press and recovery](../../Attachments/Wyatt/Effects/Sleeve/03-Contact.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Sleeve/03-Contact.txt) | Neutral Wyatt, two pats | Close the eyelids on the firm press. Let the shoulders settle and the eyes lift to the player. Use one narrow wisp of smoke. |

### Flame and hand contact

These frames show the effects pass. The [later face pass](#comparing-the-expressions-in-unreal) preserves both hand contacts.

![Wyatt notices the smaller flame, pats the cuff, sees the flare and recovers](../../Attachments/Wyatt/Effects/Sleeve/Refined.jpg)

| Guide for the press and recovery | In Unreal |
| --- | --- |
| ![Closed eyes, then an embarrassed smile and a single wisp](../../Attachments/Wyatt/Effects/Sleeve/03-Contact.jpg) | ![The hand covers the seam, then the shoulders settle as smoke lifts](../../Attachments/Wyatt/Effects/Sleeve/Contact.jpg) |

The hand lands lower than in the drawing because the singe is on the seam immediately above the cream band. Watch for two contacts at local frames 37 and 50. The second is the firmer one, with eyes closed. The right hand lifts away as his eyes return to the player. The last wisp fades before the clip ends. Advancing past both descriptions fades the fire with the arm motion and releases the pose into the apology.

### Sleeve expression guides

Use the [four Nano Banana 3 studies](../../Attachments/Wyatt/Effects/Reactions/studies.json) to check the eyes and lip line at the two pauses. Match the supplied [surprise](../../Attachments/Wyatt/Effects/Reactions/Surprised.png) and [embarrassment](../../Attachments/Wyatt/Effects/Reactions/Embarrassed.png) first if a study differs. Start both searches with the same [game neutral](../../Attachments/Wyatt/Effects/Reactions/Neutral.png). The second passes use frames from the original game take to place each choice on Wyatt.

| Study and prompt | Decision |
| --- | --- |
| [Discovery alternatives](../../Attachments/Wyatt/Effects/Reactions/01-Discovery.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Reactions/01-Discovery.txt) | Use the middle study. The first reads as uncertainty and the third opens the jaw too far. |
| [Discovery](../../Attachments/Wyatt/Effects/Reactions/02-Discovery.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Reactions/02-Discovery.txt) | [Before](../../Attachments/Wyatt/Effects/Reactions/Flare.png), the turn hides the far eye. Reduce the turn, raise the lids above the lowered irises and keep a small dark opening between the lips. Keep the hand on its original path. |
| [Look back alternatives](../../Attachments/Wyatt/Effects/Reactions/01-Caught.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Reactions/01-Caught.txt) | Choose the middle smile. The first is tentative and the right one starts to look self-assured. |
| [Look back](../../Attachments/Wyatt/Effects/Reactions/02-Caught.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Reactions/02-Caught.txt) | [Before](../../Attachments/Wyatt/Effects/Reactions/LookBack.png), the chin stays low and the eyes narrow. Lift his eyes to the player, incline the inner brows and pull his right lip corner higher. Hold the lips closed as the cheeks warm and the shoulders settle. |

### Comparing the expressions in Unreal

| Pose guide | Previous game frame | Revised game frame |
| --- | --- | --- |
| ![Wide eyes following the flame](../../Attachments/Wyatt/Effects/Reactions/02-Discovery.jpg) | ![The old head turn hides most of one eye](../../Attachments/Wyatt/Effects/Reactions/Before-Discovery.jpg) | ![Small gasp, both irises lowered and both eyes visible](../../Attachments/Wyatt/Effects/Reactions/Discovery.jpg) |
| ![Apologetic smile with the right cheek raised](../../Attachments/Wyatt/Effects/Reactions/02-Caught.jpg) | ![The old smile is fading as his chin drops](../../Attachments/Wyatt/Effects/Reactions/Before-Caught.jpg) | ![Closed smile and steady eye contact](../../Attachments/Wyatt/Effects/Reactions/Caught.jpg) |

These are matching crops around frames 23 and 82 of `A_Wyatt_Sleeve`. Check the [first flare](../../Attachments/Wyatt/Effects/Reactions/Game-Discovery.jpg) and the [look back](../../Attachments/Wyatt/Effects/Reactions/Game-Caught.jpg) at dialogue distance too. The flare is lower in the game than in the supplied reference. Keep its position on the seam so the original hand contact still works. The close camera shows the apartment’s warmer lighting and a softer cheek crease than the study.

The first test kept the chin too low and the lower teeth caught the light. Freeze the head at the peak, vary the jaw, lip funnel and lower lip together, then check tooth visibility. The revised `Gasp` shadows the lower teeth. The second pause uses `Embarrassed` and the `RestCaught` stance. Check the smile before, during and after the body blend. It should survive both the hand dropping and the text advancing. See the [frame cues and controls](Wyatt%20walkthrough.md#playing-the-sleeve-reactions).

## Fuse box

![Existing game with Wyatt airborne and light streaks beside the door](../../Attachments/Wyatt/Effects/Panel/Gameplay.jpg)

**First pass.** Short streaks to the left of the door lose their connection to the panel as Wyatt moves in front of it.

**Target.** Keep the brightest cool glint between the fuses. Let a few longer, warm trails fall under gravity, thinning to scattered points above the plant. Keep Wyatt’s face and fingers clear.

![Nano Banana placement study for the sparks behind the landing](../../Attachments/Wyatt/Effects/Panel/02-Landing.jpg)

| Study and prompt | Inputs in order | Decision |
| --- | --- | --- |
| [Three discharges](../../Attachments/Wyatt/Effects/Panel/01-Choices.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Panel/01-Choices.txt) | [Open panel](../../Attachments/Wyatt/Effects/Panel/Panel.png) | Use the left origin, middle streaks and sparse falling tips from the right. |
| [Wide camera](../../Attachments/Wyatt/Effects/Panel/02-Landing.jpg) · [Prompt](../../Attachments/Wyatt/Effects/Panel/02-Landing.txt) | [Landing frame](../../Attachments/Wyatt/Effects/Panel/Landing.png), three discharges | Judge the light and falling trails here. Keep the original landing pose, face, environment and camera. |

### Fuse box in the revised game

![Wyatt landing beside the revised panel with light falling away behind his hand](../../Attachments/Wyatt/Effects/Panel/Refined.jpg)

Compare with the wide study above. The original game screenshot shows an earlier phase of the jump. This view catches the outstretched hand just before touchdown. The cool flash sits on the center strip between the four fuses. Hot tips fall down and left behind Wyatt’s arm, then shrink as they approach the plant. The door reopening and Wyatt’s last “Bye” get a smaller pulse. The landing shower plays once.

## Recheck the result

Use the [rebuild and review steps](Wyatt%20walkthrough.md#rebuild-and-review) with the full character. Review once with the dialogue UI and once in close-up. The shot list below uses centimeters relative to the stand mark and horizontal field of view at 16∶9. Positive camera distance points from Wyatt toward the dialogue camera. Aim along this same centerline at the listed height.

| Shot | Camera distance | Camera height | Aim height | Field of view |
| --- | --- | --- | --- | --- |
| Finger detail | 145 | 140 | 125 | 25° |
| Finger dialogue study | 166 | 160 | 143 | 45° |
| Sleeve | 202 | 157 | 128 | 52° |
| Sleeve expressions | 202 | 157 | 154, aim 3 cm to screen left | 28° |
| Landing | 354, offset 126 to screen left | 144 | 104 | 58° |

The expression comparisons use the same 1920 × 1080 view for both takes. Crop a 986 px square at (424, 92) for the first flare and 740 px at (544, 48) for the look back. Measure from the top left. The regular player camera and dialogue framing stay in the game.
