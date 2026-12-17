---
tags: [art, characters, blender, workflow]
status: implemented
---
# Refining a rigged character

Start with the character people recognize. Preserve the body rig, distinctive proportions and working surfaces. Choose one region, make the smallest repair that lets it move convincingly, and judge it both in isolation and back on the character.

| Original headshot | Finished Blender performance |
| --- | --- |
| ![Wyatt with the original glasses and baked facial details](../../Attachments/Wyatt/original.png) | ![Wyatt smiling through the copper frames](../../Attachments/Wyatt/smile-glasses.jpg) |

[Watch Wyatt’s 12-second reel](../../Attachments/Wyatt/wyatt-expressions.mp4) · [Follow the worked example](Wyatt%20walkthrough.md) · [Copy the worksheet](Character%20pass%20template.md)

## Brief for the next character

> Follow the character refinement guide in `docs/03 Art & Audio/Character Refinement/Character refinement.md`. Work on [character and region] in [source file]. Keep [identity cues, rig and attachments] intact. The test is [motion] at [view and distance]. Capture a baseline and isolate the cause. Generate and refine Nano Banana 3 guides before building. Prove the repair on one side or pose, then test the full motion with adjacent parts visible. Deliver the neutral source, matched before and after views, a motion test and a completed pass worksheet. Identify anything that still needs engine verification.

## Which tools to use

| Task | Tools used on Wyatt | Reusable starting point |
| --- | --- | --- |
| Read the original asset, measure and isolate parts | Blender 5.2.3, `bpy`, BMesh, `mathutils`, the evaluated dependency graph and BVH trees | [Source and separation](Wyatt%20walkthrough.md) and the [capture script](../../../Tools/Art/CharacterRefinement/studio.py) |
| Explore a change or an obscured contact | Gemini API, Nano Banana 3 and a Python request helper | [Prompt archive and reference order](Reference%20prompts.md) |
| Fit curves, interpolate a patch or transfer material | NumPy arrays, SciPy splines, sparse graphs and distance transforms, xatlas, OpenCV, a C++ triangle rasterizer and the Unreal Python commandlet | [Projection procedure and data layout](Projection%20painting.md) |
| Pose, validate and deliver | Blender shape keys, drivers, actions, Cycles, FFmpeg and OpenCV | [Pose values, timing, render and video commands](Expression%20replay.md) |
| Stage a dialogue gesture | A neutral game capture, Nano Banana 3 pose studies, the existing Blender skeleton and Unreal playback | [Pose library, gaze targets and clearance checks](Wyatt%20body%20poses.md) |

Use Nano Banana 3 to establish the visual target for each pass. Choose the repair tools after reviewing the guides. A weight repair can stay entirely in Blender. Projection is useful where the mesh lacks surface detail.

## Starting a new region

1. **Define the test shot first.** Name the action, the camera distance and the detail that must survive. For Wyatt, a broad smile had to expose teeth while the jaw stayed closed. For a hand, the thumb might need to meet the index finger without flattening either pad. Record what must stay fixed.
2. **Save a baseline.** Duplicate the editable source. Record units, axes, object transforms, bone names, parents and rest matrices, weights, shape keys, drivers, actions, UV layers, material slots and texture color spaces. Keep a rest render and an evaluated pose. Pack the images or document relative paths. Reopen the copy before relying on it.
3. **Expose the defect.** Capture the same angle lit, unlit, clay and with edges visible. Hide attachments, then isolate them. Turn one joint at a time. Use the table below to decide which layer needs work.
4. **Iterate on guides before building.** Start with the [reference workflow](Reference%20prompts.md). Generate alternatives from a clean view, inspect them and send the strongest one back to Nano Banana 3 with targeted corrections. Repeat until the gesture, material or effect reads at game scale. Record the selected image and the features to carry over. For a new effect on an existing pose, give the effect its own study.
5. **Repair and transfer.** Fix erroneous skinning before judging a deformation. Separate independently moving or materially distinct parts. Preserve shared boundaries. Test the structural edit in clay, then transfer existing paint or [project new pigment](Projection%20painting.md). If starting with a paint study, expect to rebake changed patches once the geometry settles.
6. **Make contact the basis of motion.** Author the pose with the strictest contact first. Work out the opposite extreme and the halfway path. Add correctives for folds, sliding or contact. Fit the follower pieces to the same trajectory. Retain the rig’s familiar neutral pose and control directions for animators.
7. **Review, integrate and reopen.** Walk through the tests below, compare the candidate to the baseline and chosen guide at the same camera angle, and promote only the validated source. Keep lights, cameras and performance actions in a review scene. Record what was tested and what still requires an engine check.

## Find the layer responsible

| Observation | Discriminating test | Next operation |
| --- | --- | --- |
| A painted crease stays dark in every pose | Route base color directly to emission. Rotate the key light in a separate lit render. | Remove painted shading from albedo. Restore depth with geometry, height or roughness. |
| A bright band moves incorrectly with light | Disable bump and normal maps, then compare a copy with recalculated normals. | Check tangent UVs, split normals, map color space and winding before resculpting. |
| A spike remains in clay after hiding an attachment | Inspect boundary edges, face incidence and disconnected fans around one vertex. | Trace the last sound ring and repair just the malformed patch. |
| The shape looks right at rest and drifts on a turn | Compare the posed mesh to a rigid transform of its parent bone. Temporarily assign full parent weight on a copy. | Repaint the rigid area and move the blend into the flexible transition. |
| A feature looks sharp in the reference and muddy on the model | Measure UV texels across that feature, inspect the registered view and sample it at native size. | Repack, change view weighting or reproject according to the limiting step. |
| End poses work and the midpoint clips | Scrub quarter steps in clay with the underlying object visible. | Sculpt a midpoint corrective and drive all attached parts from the same master. |
| The pose is technically clean but reads wrong | Compare the silhouette, line of action, corner heights and gaze at dialogue size. | Adjust shape and timing. Approve the rendered performance on its own merits. |

## Capture consistent evidence

The [Blender capture script](../../../Tools/Art/CharacterRefinement/studio.py) recreates the review lighting and renders seven orthographic views in a fresh process. It writes PNGs and `capture.json` with the cameras, frame, units, hidden objects and mesh inventory. It leaves the input file on disk untouched. Use a new output folder for each pass.

Run from the repository root after fetching the source art with Git LFS. The examples use the macOS Blender executable. Substitute a local Blender path on other systems.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
MODEL="Art Source/Character Art/Faulty Wiring/Studio/Wyatt.blend"
TOOL=Tools/Art/CharacterRefinement

"$BLENDER" -b "$MODEL" --python-exit-code 1 -P "$TOOL/studio.py" -- \
  --center 0 0 161.7 --span 42.2 --hide Glasses --output Saved/Review/Lit

"$BLENDER" -b "$MODEL" --python-exit-code 1 -P "$TOOL/studio.py" -- \
  --center 0 0 161.7 --span 42.2 --hide Glasses --clay \
  --views Front 01-Left-45 06-Low --output Saved/Review/Clay
```

- The camera looks from negative Y toward the subject, with Z up. Aim `--center X Y Z` at the region in world units. `--span` sets the vertical field in the same units. Leave room for the whole motion. The script assumes a character-scale scene and keeps the camera 300 units away.
- Use `--height 500 --samples 3` for scouting. Defaults are 1120 × 1400 and 16 samples. Repeat `--hide` for additional objects. Omit it to restore the file’s visibility settings. Clay overrides every visible material, so hide transparent lenses if they obstruct the view.
- A fresh capture uses one consistent span for all seven views. Wyatt’s historical front plate used a different crop. [Projection painting](Projection%20painting.md) explains the conversion.
- For emission and wire overlays use a review copy. Connect the sampled color directly to Emission at strength 1, or overlay polygon edges over a clay capture. Keep the same evaluated frame, lens, exposure and crop. Store these separately from the lit views.

## Protect the rig while changing geometry

**Separation.** Flood-fill linked vertices from an unambiguous seed. Inspect the component in isolation and with its parent hidden. For a clean split, compare the union of the outputs with the input. Compare position and weight tuples with multiplicity, then cyclic face loops including per-corner UVs. Preserve winding. Rotate the parent and compare evaluated positions again. Vertex numbers alone cannot establish equality after separation.

**Local surgery.** Record the old-to-new vertex, polygon and loop correspondence. Lock the border, preserve seams and materials, and rebuild only the interior. For each retained shape key, apply the same base displacement to retained vertices. For new points, interpolate each key’s displacement relative to its Basis, then add that displacement to the new base. Transfer weights from a suitable surface triangle, normalize and check the joint transition. Transfer UVs per face corner so a seam keeps both values.

**Rigid drift.** Use the evaluated mesh in a common coordinate system. Let `B0` and `Bt` be the parent bone’s world matrices in neutral and at the test pose. For a neutral world point `p0`, the expected position is `Bt @ inverse(B0) @ p0`. Compare this to the evaluated world point at time `t` with facial controls at rest. Multiply the distance by `scene.unit_settings.scale_length × 1000` for millimeters. Measure the rigid landmarks separately from the deliberate joint blend. Inspect the largest outliers as well as the median.

**Contact.** Build acceleration trees from evaluated polygons in one coordinate frame. For self-intersections, exclude adjacent faces sharing vertices. Name intended contacts narrowly, such as the innermost lid return against the globe. Check for gaps independently by measuring paired seam vertices. A collision-free open seam can still be wrong.

## Transfer the method to another part

These are suggested applications of the same tests. Wyatt’s head is the completed example.

| Region | Preserve | Author first | Exercise before sign-off |
| --- | --- | --- | --- |
| Finger and prop | Knuckle pivots, nail beds, palm width | Grip with fingertip pads touching the prop | Open hand, half curl, grip, wrist twist. Inspect pad compression and nail clearance. |
| Elbow and sleeve | Joint center, cuff width, cloth pattern | Flexed elbow with compressed inner folds | Straighten and rotate the forearm. Track the outer seam, volume and pattern stretch. |
| Boot and trouser | Sole shape, heel, cuff overlap | Planted foot and deepest ankle bend | Roll onto the toe and squat. Check sole contact and hidden surfaces under the cuff. |
| Strap, braid or cable | Anchors, cross-section, route | Tightest bend through the motion | Twist the torso and raise the shoulder. Check sliding, clearance and texture direction. |

For each new region, measure its landmarks, tolerances, view angles, material masks and joint range afresh. Reuse the decision process and the evidence format. A vertex index, pixel mask or corrective calibrated to Wyatt belongs to his source revision.

## Review and delivery

- **Anatomy and construction** — Check front, both three-quarters, profiles, high and low views. Look under accessories. Confirm thickness, believable attachment, hidden surfaces, negative space, continuity and left/right asymmetry.
- **Material response** — Compare emission, studio, side, rim and soft window light. Rotate the light. Look for double shadows, painted highlights, glossy cloth, seam bleed and stretched pigment. Review at both close-up and in-game framing.
- **Motion** — Test neutral, extremes, 25%, 50%, 75%, compound controls and the actual interpolated frames. Test attachments off and on. Confirm the driven pieces follow and the rig returns to neutral. Log known contacts, unexpected intersections and untested combinations.
- **Source integrity** — Reopen the saved file in another process. Compare rest matrices, retained geometry, weight sums, UV loops, material assignments, packed images, existing actions and driver validity. Keep a rollback copy until the comparison passes.
- **Engine handoff** — Track Blender approval and in-game acceptance separately. Export an isolated test, check scale, skeleton, morphs, drivers or their baked equivalents, material channels, attachment motion, LODs and performance in the target camera. Keep the installed game asset in place until that test succeeds.

The [pass worksheet](Character%20pass%20template.md) records the inputs, decision, tests and outstanding work. [Wyatt’s walkthrough](Wyatt%20walkthrough.md) includes the actual source locations, choices and validation results.
