---
tags: [art, characters, blender, wyatt]
status: implemented
---
# Wyatt from the original rig to the glasses reel

[Reusable workflow](Character%20refinement.md) · [Reference prompts](Reference%20prompts.md) · [Projection painting](Projection%20painting.md) · [Recreate the reel](Expression%20replay.md) · [Remaining animation plan](Wyatt%20animation%20plan.md)

Wyatt is Faulty Wiring in *I Can Fix Him*. The copper curls, amber eyes, glasses, thin leads up the jaw and braided cable neck are identity cues. His shy, flirty and worried expressions need to read through the rims. The brief was to keep the existing character and make those features work in a close-up.

[Original front concept](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Faulty%20Wiring-front.png) · [Character notes](../../02%20Design/Characters/Wyatt.md) · [Neutral Blender source](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Studio/Wyatt.blend) · [Finished video](../../Attachments/Wyatt/wyatt-expressions.mp4)

## 1. Establish the source and scale

The raw Tripo FBX and its sibling `.fbm` directory are under [Faulty Wiring](../../../Art%20Source/Character%20Art/Faulty%20Wiring/). The [project preparation script](../../../Tools/Art/prepare_characters.py) converts the imported height to 180 cm, applies scale and rotation and exports the armature and meshes without animation. This avoids carrying the unit conversion on the root bone. Its output for Wyatt was `SourceArt/Generated/Characters/FaultyWiring.fbx`.

The prepared FBX was the starting point for the edits. That path is generated locally. The preparation script processes every listed character and can overwrite those generated FBXs. To revisit the completed work, open the Studio blend directly. For a single fresh conversion, use the script’s `convert` routine in a separate working copy with only the desired mapping and a scratch destination.

In a clean Blender scene we set metric scale to 0.01, imported the prepared FBX, resolved the four stripped image paths by basename against the matching `.fbm` folder and packed them. We checked the roughly 180-unit height, the 80-bone armature, original UVs and posed geometry. We rendered the original head before editing. All Blender examples here use 5.2.3 LTS.

## 2. Separate the eyewear before judging the eyes

The frames belonged to the same object as the face but formed a disconnected component. We selected one verified rim vertex and traversed its linked edges. The selection contained **380 vertices and 398 polygons**. Separating the selection left 27,637 vertices on Wyatt. Both objects retained the armature and the original material at this stage.

We reopened the saved file and compared positions, vertex-group weights, oriented polygon loops and per-corner UVs for the union of the pieces. A head rotation produced matching evaluated positions. With that baseline secure we rendered the same camera with glasses on and off, plus an isolated view of the accessory.

The accessory studies used the frame silhouette and face palette. The fit sheet put three alternatives on the same head. **A was selected** for the single copper strand, arched bridge and small binding coils. [Construction sheet](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/Copper%20Wire/Wyatt-Wire-Studies.jpg) · [Fit sheet](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/Copper%20Wire/Wyatt-Wire-Fit.jpg)

- Average cross-sections of the original rims for control points. Smooth the centerlines with interpolating splines. Sweep round sections along them, projecting the preceding radial axis onto each new tangent plane to avoid flips. Distribute accumulated twist around a closed loop.
- Model the bridge, coils, hinge barrels, endpieces, thin temples, ear returns, pad stems, translucent pads and curved clear optics separately within `Glasses`. Use selection groups for editing. The rim radius was 0.092 cm, the binding wire 0.058 cm. These are fitted dimensions.
- Separate drawn copper, polished bindings and darker recesses. The lens material mixed in 97.5% transparency to preserve eye readability. Assign the entire frame to `head` at weight 1.
- Cast rays against the evaluated head around the bridge and temples. Inspect intersections by part. Check nose support, the ear hook, fringe, lashes and side wires together through head turns. Keep attachment contact and remove unintended penetration.

## 3. Set the visual target from the real head

The front cleanup study used only the glasses-off render. Across four variants we kept the camera, age, silhouette, gaze and expression fixed. The choices were cumulative.

| Decision | What carried forward |
| --- | --- |
| [C](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/Face%20Cleanup/C-Expressive-Eyes.jpg) | Facial proportions, eyes, cheeks, skin and expression |
| [D](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/Face%20Cleanup/D-Full-Polish.jpg) | Hair finish and curl definition only |
| [E](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/Face%20Cleanup/E-Wyatt-Copper.jpg) | Combined C and D with the original render showing the path of the jaw leads |
| [F](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/Face%20Cleanup/F-Wyatt-Cloth-Wiring.jpg) | One material language from the jaw into the neck, with old cloth insulation and intermittent exposed copper |

We then captured two three-quarter views, both profiles, a high view and a low view. For each edit the first image controlled camera and silhouette. F controlled finish. [Inspect the original camera pairs](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/F%20-%20Angle%20Studies/). We trusted landmarks that repeated across views, checking them against actual geometry. Differences in generated ear position or curl placement do not constitute measured depth.

## 4. Clean the surface and build the wiring

On the existing head, we used a local adjacency graph to relax rough jaw and socket transitions, recovered volume after smoothing, adjusted brows and chin, and fitted the underlying jaw surface beneath the old raised detail. Small masked displacements and local normal repairs protected the unaffected body. We added `Portrait` UVs and a clean base paint layer while retaining the body UV set.

The jaw and neck needed actual relief. We laid out a core inside the collar, crossed leads at the throat and ran individual strands beneath the ears and along the jaw. Arc-length sampling of cubic splines gave even rings. A transported radial frame kept each tube and weave stable through bends. We seated the ends inside the surrounding surface and checked the underside with the bundle hidden.

**Cable shading.** `Wyatt • Wiring` uses `Cable weave` UVs. U runs around the circumference in a selected strip and V follows distance along the lead. The 2048² atlas has eight strips, four cloth colors and corresponding worn variants. Opposing diagonal thread patterns alternate over and under. A staggered irregular mask reveals longitudinal copper under a darker frayed edge. The mask also changes roughness, height and metallic response. This keeps the same lead recognizable through a bare interval.

**Binding.** For each tube ring, find the nearest suitable body triangle to its center. Barycentrically interpolate the triangle’s vertex-group weights, keep the four strongest influences and normalize. Give the whole ring the same result so it stays round. Inspect the chin-to-neck transition manually. Nearby surfaces can belong to different moving regions.

**Paint transfer.** We converted F and its six views to unlit references and registered them to Blender renders in Unreal Python. The first shared 3072² atlas allocated only about 30 texels to lip height. Separate 4096² face and hair atlases raised that to about 168. Reprojecting from native images kept detail that enlarging the finished map could never supply. [See the full projection procedure](Projection%20painting.md).

## 5. Identify structural defects and fix skinning first

After the projection we compared the seven views again in color, clay and edge overlays. We removed the eye surfaces and wires temporarily, compared normals and turned the head with the neck held still.

- The outer lid spike remained with the eye hidden. Across the lid regions 28 edges had three incident faces. The two original amber eye surfaces were open caps, each with 65 vertices and a 16-edge boundary. The brows were separate strips.
- Under the wires we found jaw slits and a gap below the chin. The mouth was a groove in continuous skin. The teeth and cavity needed for a speaking pose were missing.
- On the initial 30° turn the median unintended movement relative to the rigid head was about 7.4 mm at the lips and 11.7 mm at the chin. The glasses stayed rigid. That control experiment isolated the skin weights as a major source of distortion.

We proved the correction by binding the rigid facial zone to the head in a copy. We moved the transition into the neck, then applied the principle to lids, brow attachments, the jaw and matching lead roots as each region was repaired. We repeated yaw ±30° and pitch ±20° under a camera and lights aligned with the head. The later jaw checkpoint measured less than 0.001 mm maximum residual on its sampled rigid lip, chin and chin-cable points. This measures rigid following. The flexible neck transition still needs visual review.

## 6. Prove one eyelid, then fit its partner

| Original edge layout | Generated clay study |
| --- | --- |
| ![Malformed eyelid edge layout around the visible eye](../../Attachments/Wyatt/eye-edges.jpg) | ![Open, intermediate and closed lid references](../../Attachments/Wyatt/lid-study.jpg) |

Wyatt’s **right** eye is on the viewer’s **left** in a frontal render. It is the less obstructed side. We captured a clay study with the brow and corners anchored, then replaced the malformed faces inside one sound surrounding loop. We retained the original eye caps in the main mesh. The exposed patch and the intended gaze range did not require a complete replacement sphere.

1. Fit the visible globe and preserve the iris center. Build concentric rows for the hidden return, wet margin, rolled edge, upper fold and lower transition. Keep volume at the corners. Inspect the medial tear corner and the outer taper separately.
2. Treat a gently **closed** eye as the skin and texture baseline. Lay down a continuous curved contact seam. Spread the upper skin smoothly over the globe without painting in the open fold. As it opens, gather the mobile skin into a narrower fold. Fit a separate halfway pose on the globe.
3. Put the new islands into padded unused space on the face maps. Reconstruct pigment hidden by the open lid. Test the eye alone in emission. Use a wet coat and controlled corneal normals for a moving glint. The amber pattern was recoverable, so another generated eyeball pass was unnecessary.
4. Add fine tapered lash bundles following the rim, a lower waterline, an inner corner and brow fibers as independently inspectable meshes. Embed roots slightly. Drive each moving part from the corresponding lid or brow controls.
5. Review open, half and closed under studio, window, side and rim lighting. Check a three-quarter angle, a turn, a nod and glasses clearance. Transfer the construction to the other socket, adapting the boundary, winding, brow and UVs for that side.

| Open | Halfway | Shut |
| --- | --- | --- |
| ![Open eyelids](../../Attachments/Wyatt/blink-open.jpg) | ![Half blink](../../Attachments/Wyatt/blink-half.jpg) | ![Contact seam at full closure](../../Attachments/Wyatt/blink-shut.jpg) |

**Preserve the animator’s controls.** The authoring copy could open from closed. The neutral production rig uses an open Basis, with `eyeBlinkRight` and `eyeBlinkLeft` running from 0 to 1. For each vertex let O, M and C be the open, fitted midpoint and closed coordinates. The additional shape stores the displacement `M - (O + C)/2` relative to the Basis. Its driver is `4*b*(1-b)`. The evaluated position is

```text
(1-b)*O + b*C + 4*b*(1-b)*(M - (O+C)/2)
```

The correction is zero at both ends and exact at the fitted midpoint. Apply it to followers too. We compared the closed-authoring and open-neutral meshes at five blink positions.

**Gaze.** The object properties `Gaze X` and `Gaze Z` drive sine, cosine-minus-one and mixed rotation terms around fitted pivots. This turns the existing eye vertices rigidly even on a diagonal. Positive X looks toward Wyatt’s left. Positive Z looks up. Vertical lid follow fades with `1 - blink`, so gaze cannot pull apart the closed seam. The paired-eye sweep sampled 25 directions within ±12° horizontal and ±8° vertical and ten blink positions per eye. The inner return is allowed inside the globe. Other lid rows, lashes and glasses were checked separately.

## 7. Repair the jaw and create a working mouth

Hide the wires. Trace each free edge and over-connected fan. Remove doubled or folded faces, separate pinched fans and bridge the intended gaps into sound rings. Retain both sets of loop UVs outside the repair. Move the retained vertices consistently across every existing key and reset normals on affected loops. The jaw checkpoint matched both UV sets on 32,220 retained faces.

Split the original lip groove along its contact loop. Keep common corner poles, add separate upper and lower margins and interpolate rows for the lip roll. Refine the curves while retaining the original border vertices. Continue the wet margin into a closed, widening oral cavity. Add separate arched upper and lower teeth with distinct crowns and gums, plus a tongue. Keep upper teeth with the skull. Rotate and translate lower teeth and tongue with jaw opening. Blend the chin, lower lip and nearby wires into that movement. Remove the old painted black seam.

Test M, AA, F, EE, O, purse and release, then smiles, asymmetric corners and combinations with brow and eye controls. Inspect the inside at a low angle and the corners from both sides. The jaw study checked 115 frames across the reaction and articulation actions, 256 additional mouth poses and 270 lid and gaze combinations per eye. [Inspect the open-mouth construction](../../Attachments/Wyatt/bite.jpg).

## 8. Give hair an independent surface

| Scalp beneath the curls | Separated hairstyle |
| --- | --- |
| ![Scalp under the separated hair](../../Attachments/Wyatt/scalp.jpg) | ![Isolated sculpted locks](../../Attachments/Wyatt/hair.jpg) |

Separate the original locks along the inspected boundary. Round the coarse exposed scalp above the moving brows, close the hair’s hidden return, relax rough internal joins and taper the side curl. Seat the roots slightly inside the scalp. Keep clearance at the ear rims, brows, hinges and wires.

The result retained 20,821 non-hair vertices and added 448 scalp points. `Wyatt • Hair` has 9,436 vertices and 11,972 polygons, bound to `head`. We compared existing shape positions and weights on the retained vertices, checked winding, connectivity, area and closure and exercised turns and nods.

The `Portrait` layer supplies paint. `Curl direction` supplies the shader tangent. We estimated the ridge direction from changes in neighboring normals, smoothed the direction field, and oriented local UVs along each curl. Overlap in that second layer is intentional. The four hand-keyed controls are `Fringe sway`, `Fringe lift`, `Crown sway` and `Nape sway`, each from −1 to 1. The hair follow action is available separately. The glasses reel uses head motion without a separate hair simulation.

## 9. Turn the expression sheet into poses

We gave Nano Banana one neutral glasses-off render and requested twelve expression tiles. We first posed the rig from the written cues, compared corresponding crops, adjusted eyes, gaze, brows and lips independently, then checked readability through the lenses. The sheet served as acting direction. All final frames were rendered from the rig.

| Wink direction | Blender performance |
| --- | --- |
| ![Generated wink target](../../Attachments/Wyatt/expression-target.jpg) | ![Rendered wink in glasses](../../Attachments/Wyatt/wink.jpg) |

The mouth corners still hooked downward. With the jaw shut, the existing smile sealed the lips. Opening the jaw introduced a dark gap. We isolated **one full smile** in its own Blender copy before changing the other expressions.

- Add `mouthSmileTeeth` so the upper and lower lip margins can separate while `jawOpen` remains zero. Lift the corners outward through the surrounding cheek. Continue the offsets into the inner lip and fade them into the cavity.
- Fit the fixed dental arches so upper teeth dominate and only a small band of lower teeth shows. Check front and oblique views. Adjust the inner cheeks under funnel, frown, pucker and jaw motion, and reduce the rearward movement of the F shape to clear the teeth.
- Pair the full smile with 0.27 squint per eye, 0.15 outer brow lift and 0.08 inner brow lift. Keep the subtle dimples of the preferred Blender test. Carry the corner lift into the individual left and right smile shapes so asymmetric and restrained smiles benefit too.

| Generated direction | Selected Blender smile |
| --- | --- |
| ![Smile target with deeper dimples](../../Attachments/Wyatt/smile-target.jpg) | ![Chosen full smile with closed teeth](../../Attachments/Wyatt/smile.png) |

The standalone test ran for 48 frames. The integrated rig passed 300 sampled states across presets, changed earlier presets and individual controls. The final reel passed 288 frame checks with the actual moving glasses and hair, including lid, lash, oral and driver checks. We confirmed the reference smile and dental geometry, neutral base mesh, existing weight assignments, UVs, action list, 80-bone armature and ten packed images against the immediately preceding source or the chosen test as appropriate.

[Recreate the performance](Expression%20replay.md) for the exact controls, timings, rendering and encoding commands. These checks cover the Blender source and sampled combinations. Unreal reimport, gameplay LODs, shader parity and runtime morph behavior remain separate work.

## 10. Carry the finish down to the shoes

Start from the neutral rig after the glasses reel. Compare the front, profile and back with the character notes. Preserve the slight build, thigh-length coat, open collar, exposed hands, charred hems and bare cable ankles. Keep the back free of leads. Render the same poses with the same cameras and lights on both sides of the edit.

| Before the body pass | Updated Blender source |
| --- | --- |
| ![Original silhouette](../../Attachments/Wyatt/body-Before-Front.jpg) | ![Updated silhouette](../../Attachments/Wyatt/body-After-Front.jpg) |
| ![Distorted shirt closure](../../Attachments/Wyatt/body-Before-Torso.jpg) | ![Fitted placket and buttons](../../Attachments/Wyatt/body-After-Torso.jpg) |
| ![Original forearm](../../Attachments/Wyatt/body-Before-Arm.jpg) | ![Individual cables and wrist binding](../../Attachments/Wyatt/body-After-Arm.jpg) |
| ![Original shoes](../../Attachments/Wyatt/body-Before-Boot.jpg) | ![Finished derbies](../../Attachments/Wyatt/body-After-Boot.jpg) |

**Separate the causes of the defects.** Compare a clay render with the textured view. Use connected components for separate pieces and UV islands to identify surfaces welded into the same mesh. A small edge at the wrist had three incident faces. Split the shared wrist vertices, copy the loop UVs, bone weights and every shape coordinate, then close the small triangular gap under the collar. Preserve the existing vertex order and apply the same body offsets to every shape key.

**Build the braid around the original limb.** Fit cross sections in limb space and narrow the original surface into a dark core. Place lengthwise strands under two opposing sets of cable pairs. Alternate the depth of the crossing strands, advance UVs by distance along each path and reuse the fabric and copper material from the neck. Vary the exposed copper positions. Bind each ring together, blending from the upper limb to the twist bones and into the hand or foot. Extend the ends inside the wrist binding, sleeve, shorts and shoes. The four new meshes contain 39 cables per forearm and 43 per calf.

**Fit the clothing and hands.** Relax the two folded shirt patches with their boundaries fixed, then fit a continuous stitched placket over the closure. Seat the original button backs inside the new rims. Transfer nearby shirt weights to the new pieces. Cast rays toward the fingertip surfaces to fit ten curved nail shells and use the distal finger weights. Fit the twelve eyelets to the original lace endpoints. Keep the heels on the foot bones and blend into the ball bones near the toe.

**Bake in the original UVs.** Interpolate each texel's position on the source triangles. Classify the garment, hand, binding and shoe regions before adding fabric grain, compression folds, burned edges, palm lines and leather details. Pad the charts. The packed 4096 × 4096 images are `Wardrobe.png` for sRGB color and `Weft.png` for non-color roughness, bump height and metallic in R, G and B. The material uses the original body UV layer. The braided cables use their own weave UVs. The file now has twelve packed images.

| Deep elbow bend | Knee flexion |
| --- | --- |
| ![Braid entering the raised sleeve](../../Attachments/Wyatt/body-elbow.jpg) | ![Cables below the singed shorts](../../Attachments/Wyatt/body-knee.jpg) |

**Test the transitions.** Check the closed hand, elbow, knee and shoe in motion. A cable cleared the cuff in a moderate bend but crossed the front of the sleeve at a deeper angle. Raise the front of the roll, broaden the weight transition and extend the braid under the cuff. Check the neutral arm again for an exposed core. Distinguish the ends tucked inside clothing from visible intersections.

**Reopen and verify.** The saved model retained all 80 bone rest matrices, 40 shape keys including Basis, and head weights and UVs above 150 cm. The 288-frame expression replay passed the same contact and driver checks. The seven additional meshes have closed edges and normalized weights. The original character still has open component boundaries. This is a layered Blender source with 316,058 base mesh triangles across the scene, including 143,496 for the four limb braids. For runtime, budget the braid detail separately and test the imported poses and materials in Unreal.

## 11. Prepare a separate Unreal mesh

The [Studio mesh](../../../Content/ICanFixHim/Characters/FaultyWiring/Studio/SK_Wyatt.uasset) shares the existing Faulty Wiring skeleton. Its dialogue idle is a copy of the retargeted motion with adjusted head and neck rotations. The encounter uses this mesh. Its mesh, materials and maps live under `/Game/ICanFixHim/Characters/FaultyWiring/Studio`. The detailed Blender source stays editable.

### Rebuild

Run from the repository root on the Mac. The [Blender exporter](../../../Tools/Art/CharacterRefinement/wyatt_export.py) starts from the same source for every level. The [map converter](../../../Tools/Art/CharacterRefinement/wyatt_maps.py) uses NumPy and OpenCV. Generated FBXs, maps and manifests go to the ignored `SourceArt/Generated/Wyatt` directory. The [importer](../../../Tools/Editor/import_wyatt.py) replaces assets in the Studio folder. Run the [validator](../../../Tools/Editor/validate_wyatt.py) in another process so it reads the saved packages.

```sh
set -e
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
UE="/Users/Shared/Epic Games/UE_5.8/Engine/Binaries/Mac/UnrealEditor-Cmd"
SOURCE="Art Source/Character Art/Faulty Wiring/Studio/Wyatt.blend"
for level in 0 1 2
do
    WYATT_LOD=$level "$BLENDER" -b "$SOURCE" --python-exit-code 1 -P Tools/Art/CharacterRefinement/wyatt_export.py
done
uv run --no-project --with numpy --with opencv-python-headless Tools/Art/CharacterRefinement/wyatt_maps.py
for script in import_wyatt wyatt_dialogue_idle validate_wyatt
do
    "$UE" "$PWD/ICanFixHim.uproject" -unattended -nop4 -nosound -nullrhi -stdout -FullStdOutLogOutput \
        -run=pythonscript -script="$PWD/Tools/Editor/$script.py"
done
```

### What changes in the game version

- **Geometry.** Spend the largest reduction on cable cross sections and overlapping detail. Preserve the portrait, eyewear, cuffs and shirt closure separately at each distance. The default Unreal reducer retained thousands of cable faces while dropping most buttons and parts of the frames. Use the two custom FBXs for LOD1 and LOD2. The opaque export keeps the copper frames and solid nose pads and omits the nearly transparent lens surfaces. The Blender glasses retain their original optics.
- **Skinning.** The neutral FBX contains no animation. Use frame zero for the rest pose. Match each bone and its parent by name and compare local rotation, translation and scale before trying the idle. The front waistband and shirt hem need a common blend between pelvis and lower spine so the thighs cannot pull the shorts through the placket.
- **Expressions.** Transfer every shape delta through the same edge collapses as its neutral mesh. Merge corresponding brow, lash, tear duct, jaw and mouth movement by name. The result has 39 facial targets, nine hair controls and a glasses slide. Evaluate the Blender drivers when exporting the 15 presets. In Unreal clear previous overrides and apply every entry for one preset from `model.json` → `presets` with `SetMorphTarget`. Include signed gaze weights and blink corrections. These are sampled poses. For continuous gaze or blinks, evaluate the nonlinear terms through the transition or bake additional frames.
- **Materials.** Put the appropriate UV set for each polygon in UV0. The clothing, face, hair and wire maps keep their own layouts. Sample the solid details from a fifth palette atlas. Keep color in sRGB, unpack roughness and metallic as grayscale, and derive tangent normals from height. Preserve the project reveal graph by copying the matte parent into the Studio directory and enabling morph support there. Bind the five surface materials and the hidden flyaway slot by name. Check the textures again after reopening.

### Lip alignment and tooth shading

The `Portrait` UV layer in `Wyatt.blend` aligns the painted crease with the edge where the lips meet. Check the resting pose and both corners of the asymmetric `Flirty` smile under flat lighting after changing the face map. Keep the UV changes in the Blender source so all three exports use the same alignment.

The `mouthSmileLeft` and `mouthSmileRight` shapes in `Wyatt.blend` lift and indent the corners along the painted shadow, spreading the lift into the cheek above. Both movements follow the existing smile weights during speech. To check the alignment, start with `Flirty`, set `mouthSmileTeeth` to zero and inspect the raised corner on the viewer’s left. Look for one continuous crease that curves up at the corner. A second line that persists with a plain gray material can indicate that the cheek has folded back on itself. Repeat with the regular `Flirty` pose and with `Wink` at each detail level.

The `Wyatt_Trim` slot uses `M_Wyatt_Trim`. Only the two ivory cells in the palette respond to `ToothLight`. The face controller estimates the gap between the lips from the final jaw and smile weights after speech and gestures blend. At full weight, the jaw opens the lip center by 1.477 cm and the toothy smile by 0.76 cm. The enamel base color multiplier eases from 0.14 at closure to 1 at 0.76 cm. Recheck those distances if either shape changes. A standalone mesh preview uses full brightness unless the preview drives the material parameter.

### Verification in Unreal Engine 5.8

[Open the Unreal capture review](../../Attachments/Wyatt/Unreal/review.html). Choose a body view on the left and an expression or costume detail on the right. The captures use an isolated editor scene with four directional lights and fixed exposure. The body views include the retargeted idle and a three-step test of the material's dissolve parameter.

| Detail level | Triangles reported at FBX export | Unreal render vertices |
| --- | ---: | ---: |
| LOD0 | 168,930 | 123,967 |
| LOD1 | 91,738 | 73,703 |
| LOD2 | 52,531 | 46,944 |

The Blender source has 316,058 base triangles. With the fine hairs added, LOD0 uses roughly 47% fewer triangles than the source. Triangle counts describe the exported meshes. Unreal can split vertices at shading and UV seams, and its build can remove degenerate triangles.

| Retargeted idle | Full smile | Cuff and waistband check |
| --- | --- | --- |
| ![Wyatt standing in his existing idle](../../Attachments/Wyatt/Unreal/Idle.jpg) | ![Full smile in Unreal](../../Attachments/Wyatt/Unreal/Full-Smile.jpg) | ![Shirt stays tucked during the idle](../../Attachments/Wyatt/Unreal/Outfit.jpg) |

On reload, all 80 bones matched by name and parent. The largest difference in local translation per axis was below 0.00005 cm. The original face pass checked 43 morph targets, the original idle's skeleton, all five material assignments, the 17 texture bindings and color spaces, the full-precision UVs and imported normals. We captured all 15 presets at LOD0 and forced the two lower levels to verify the neutral face and teeth smile.

## 12. Connect the performance to dialogue

The [character definition](../../../Content/ICanFixHim/Data/Dialogue/wyatt.json) points to `Studio/SK_Wyatt`. It uses the original skeleton and surge effect with the dedicated `Studio/A_Wyatt_Dialogue` idle. Keep the original mesh for rollback. The [introduction image](../../../Art%20Source/Portraits/T_Portrait_Wyatt_Studio.png) is a square Unreal render of Welcome in the reference pose with glasses, using an orthographic width of 41 cm and camera height of 163 cm. Its extra headroom keeps the curls inside the card. The live dialogue panel has no portrait.

[Wyatt’s expression file](../../../Content/ICanFixHim/Data/Expressions/wyatt.json) contains the 15 [Blender presets](../../../Tools/Art/CharacterRefinement/wyatt_poses.json) and fourteen additional reactions, including the restrained apology used in six later [spoken lines](Wyatt%20speech%20experiment.md#in-game-performance). Startled, Urgent and On guard give the [cord sequence](Wyatt%20body%20poses.md) distinct eye and brow shapes. They retain the jaw and mouth values of Alert, Annoyed and Resolute respectively. Keep the shared controls in sync when editing the Blender presets. The file is staged as game data beside the dialogue folder. The generated Blender manifest is only needed for rebuilding and comparing assets.

[The face player](../../../Source/ICanFixHim/World/FixHimFace.cpp) eases between the current controls and the destination over 0.32 seconds. An accent blends in over 0.18 seconds and begins settling 0.45 seconds after the cue. Automatic blinks close faster than they open. The player evaluates both eyelid arcs, blink compensation, lid follow and signed gaze terms from the interpolated inputs each frame while the face is moving. A replacement rig needs compatible morphs and driver equations. A missing binding disables the performance and logs the issue. The actor removes its face weights at conversation end while leaving independent hair controls alone.

### Keep eye contact through the idle

The original idle pointed the head down 8.6–13.7° over 228 keys. The tested vertical eye range is only ±8°. [Bake a dialogue copy](../../../Tools/Editor/wyatt_dialogue_idle.py) from the original animation. Lift the neck by 3.5° and the head by 7°, and correct their sideways turns by 2° and 3.5° respectively. This keeps the original breathing and sway. The adjusted head pitch ranges from −3.2° to +1.8°.

For the gaze target, measure the midpoint of the eye pivots in the reference mesh. In Wyatt’s Blender source, subtract the horizontal arc delta from a moving eye vertex to recover its X and Y pivot coordinates. Subtract the vertical arc delta for Z. Average the two sides and flip Blender Y for the Unreal import. The result is `eye_center_cm` in the expression file. Transform the camera through the inverse animated head transform and back through its reference transform. Aim from that midpoint toward the camera, applying the existing angular limits and lid corrections. Both eyes share the same controls.

The camera is the default target. A [timed look](Wyatt%20body%20poses.md#give-the-eyes-a-reason-to-move) can follow a live fingertip or a point on the page. In `v3_hold` Wyatt looks down at the grip, then lifts his chin and returns his eyes to the player. Keep the hand still through that change. The two glasses clips control their own eye direction while the finger is at the bridge.

### Check a change

1. Use the [dialogue authoring notes](../../04%20Tech/Dialogue%20Format.md#look) to validate cue coverage. Run `Automation RunTests FixHim.Character.Wyatt` in a Development Editor to check real rig bindings, the portrait, signed gaze, interrupted transitions, smile and wink recovery.
2. In a fresh test save, inspect the fuse box. Check the reveal, card and first lines. Click **wrong** to see the full smile during “He checks.” Watch the brief downward glance settle into eye contact while the choices are open. Returning from the aside should keep his eyes on the camera. Choose **electric** for the flirty response. Finish the conversation and talk again the same day. `FixHimDump` reports the mesh, selected level of detail and active face weights.
3. Repeat in a packaged Development build. Check the Wyatt files under `Data/Dialogue`, `Data/Expressions`, `Data/Speech` and `Data/Gestures` alongside the cooked Studio, portrait and voice assets. Test audio, all endings, frame time and automatic LOD changes separately when evaluating a release. Check one voiced gesture, one silent glance and both glasses pushes so a missing track is easy to spot.

## 13. Animate the glasses push

Choose “Hi, Wyatt. You’re kind of… electric.” at the first meeting. The first line of `v1_flirt` runs the entire gesture. Keep the choices, story effects and camera unchanged when testing.

### Find a readable pose

Use the in-game frame just after the glasses slip, while the hand is still clear of his face. Give Nano Banana 3 only this image and ask for a natural push, an unobstructed gaze and the same costume and wire forearm. Use the resulting push as the sole input to the next request. Ask for a quick flinch with one small spark between fingertip and copper. This preserves the pose across both images while leaving the choice of grip open. For independent hairstyle studies, start each request from the same neutral frame.

| Nano Banana 3 reference | Unreal gameplay |
| --- | --- |
| ![Index finger at the bridge](../../Attachments/Wyatt/bridge-guide.jpg) | ![The push in game](../../Attachments/Wyatt/bridge-game.jpg) |
| ![Small discharge at the fingertip](../../Attachments/Wyatt/shock-guide.jpg) | ![Blink and recoil in game](../../Attachments/Wyatt/shock-game.jpg) |

Check the hand in clay from the front, three-quarter and side views. On Wyatt the pad touches the copper wrap beside the nose bridge. Measure the closest surface point on the posed finger and transform it back into the reference pose of the distal phalanx. Do the same on the frame relative to the head. The anchors in `FGlassesGesture` use Unreal coordinates with Y flipped from Blender. Keep them in sync with the hand solve when adjusting finger angles.

### Rebuild

Start with the neutral Studio mesh and corrected idle from section 11. The [accessory controls](../../../Tools/Art/CharacterRefinement/wyatt_accessories.py) run before each mesh reduction. Re-export and import the three meshes when changing the slide geometry or static hair lift. The game mesh has 49 morphs, including five for the curls. For motion edits alone, run the following from the repository root using the same `UE`, `BLENDER` and `SOURCE` variables as above.

```sh
"$UE" "$PWD/ICanFixHim.uproject" -unattended -nop4 -nosound -nullrhi -run=pythonscript -script="$PWD/Tools/Editor/wyatt_sample_idle.py"
"$BLENDER" -b "$SOURCE" --python-exit-code 1 -P Tools/Art/CharacterRefinement/wyatt_gesture.py -- --action
"$UE" "$PWD/ICanFixHim.uproject" -unattended -nop4 -nosound -nullrhi -run=pythonscript -script="$PWD/Tools/Editor/wyatt_push_glasses.py"
```

The [shared rig helpers](../../../Tools/Art/CharacterRefinement/wyatt_rig.py) reconstruct the 30 fps idle from Unreal local transforms, reflect Y and check each reference joint against the original armature. The [glasses solve](../../../Tools/Art/CharacterRefinement/wyatt_gesture.py) adds torso and shoulder motion over the existing lower body. Start and finish on the same low-arm `Rest` as [dialogue playback](Wyatt%20body%20poses.md#playback-and-interruptions) so the fingers clear the coat tails through the blend. Regenerate and import both pushes after changing that stance. The finger target follows the head and the interpolated glasses slide. The wrist position follows from the rotated fingertip offset. The two arm lengths and an elbow pole determine the bend. Spread forearm roll across the twist bones and check every joint for sudden rotations. The optional `--action` flag saves editable body and accessory keys in `SourceArt/Generated/Wyatt/PushGlasses.blend`. The game supplies the facial performance separately.

### Make the curls stand up

Track the silhouette of individual curls from rest to peak and back. The [hair rig](../../../Tools/Art/CharacterRefinement/wyatt_static.py) uses the original 9,436 vertices. In the generated `PushGlasses.blend` the **Static curls** collection holds 26 connected pairs of bones. Each root is parented to the head. Its tip follows a few frames later. Switch to Pose Mode to inspect these controls. The forelock uses `curl_5631` and `curl_5631_tip`. Check the geometry from the side as well as the front.

For repeatable changes edit the tip index, surface reach, pivot and bend in `LOCKS`. The weights follow paths over the hair surface, so one curl can lift past another across a narrow gap. The remaining weight stays on the head. Recheck the indices after topology edits. Keep the neutral Studio source intact. Regenerating the action replaces its keys.

The game keeps the original 80-bone skeleton. During export, pose a temporary copy of the curl rig. Sample the separate root and tip displacements and the full combined pose. For each joint store the displacement of its half-turn from the straight interpolation in `StaticRootArc` and `StaticTipArc`. Each correction has weight `4t(1-t)`.

Let `C` be the combined displacement minus the two separate displacements. Add `C` to both rotations in `StaticLift` and `StaticFrizz`. Store `-C` in `StaticCoupling` and drive it with `L + T - L*T`, where `L` and `T` are the root and tip weights. The net contribution is still `C*L*T`. This keeps each isolated strand shape facing outward when Blender computes the FBX normal deltas. The old product-only corrective turned the strand rings inside out in isolation, leaving a pale highlight in Unreal even though the combined positions looked right. Update the mesh and runtime together. Evaluate all five weights after the gesture fade in `FGlassesGesture::ApplyCurlPose` so a skip follows the same bend back to rest.

At 30 fps the roots rise over frames 1–8 and the tips over 3–11, including an 11-frame blend from the current stance. Hold the roots at 84% and the tips at 82% while the glasses slide and the hand reaches up. The spark at frame 69 brings the roots to full extension at frame 73 and the tips at frame 75. The roots relax from frames 76–106 and the tips from 78–101. The hair settles once, after the discharge. Update the timing in both `wyatt_gesture.py` and `FixHimGesture.cpp`. For validation, compare the live skinned vertices in head space to the baked morphs on each frame. Check the original silhouette at rest, the lift between frames and the recoil, then review all three levels of detail.

### Shape and isolate a secondary curl

Start on the exposed surface at the base of a lock, near its root bone. Trace the surface back from the tip to find the right lock where several overlap. Draw the full length of each strand along the outside of that curl. In [wyatt_flyaways.py](../../../Tools/Art/CharacterRefinement/wyatt_flyaways.py), each entry in `GUIDES` gives a surface vertex, radius at the broadest part in centimetres, signed turn in degrees about the head’s Y axis, share of the early lift, and control points relative to the vertex. The other share follows the delayed curl tips. Use the **Flyaways** collection in the generated action to inspect the 25 rigid rotations. Each bone follows the evaluated position of its vertex in head space.

For the center forelock, isolate the front surface from the part to the upturned tip in a temporary Blender scene. Keep one secondary curl and hide the rest of the hair. Use the same head-relative camera, lighting and pose times before and after each change. A tip can look correct from the front when its root is on the wave below. The original point 5219 had this problem. Vertex 1136 follows the upper sweep toward tip 5631. The attached strand rotates 12 degrees at full charge.

The taller crown curls carry most of the movement. The swept fringe and sides stay closer to the neutral silhouette. Vary the widths of adjacent strands and turn the oval cross section slightly along each curve. Trace each resting strand against the surface of the parent lock. Pick a continuous painted streak along that path, clear of UV seams. Record its start, quadratic control point and end in `GRAIN` using the 4096-pixel Portrait atlas. Keep the same strip on all three levels of detail. To shade the strand, restrict the surface samples to the path between its anchor and the parent tip, allowing 1.5 cm of extra travel along the mesh. Blend 85% of the surrounding normal with 15% of the strand’s own normal.

Check each exported corrective on its own. The export checks the normals used for FBX against the rest shape at every strand vertex. Compare the forelock at full charge under the apartment’s bright and dim lighting, then check it through the spark and at rest.

The export protects the root vertices when simplifying the hair. The secondary curls taper along the same curve at each detail level, with fewer rings and sides at a distance. Copy every hair morph’s displacement at the pivot to the entire strand, including the four sway and lift controls. Add the strand’s rotation about that pivot using the existing five static controls. Fit the rotation at rest, halfway and fully raised. The export checks that the center of each first ring stays on the same vertex for each shape.

Fade the strand radius around its centerline as the charge changes. Keep its full length throughout the turn. In Blender, key both viewport and render visibility off when both lift and tip weights are at or below 0.01. In Unreal the sixth slot, `Wyatt_Flyaways`, uses a child of the hair material with `Dissolve` set to zero. Exclude it from character reveals and static portraits. While charged, the gesture borrows the current hair material for that slot. Clear the override when the charge ends or the animation stops.

Scrub the rise, hold and discharge from the front, three-quarter angles and back. Check for intersections past the first ring on both the way out and the return. Measure length along the curve. A tip can travel a long distance while the strand keeps its length. Recheck all three levels with sway active whenever a pivot changes.

### Check the result

| Frame at 30 fps | Check |
| --- | --- |
| 8–28 | Shoulders jump, hair lifts and the frame slides forward. |
| 55–69 | The hair stays raised while the pad tracks the rising bridge wrap. His eyes return to the player and the shy smile forms before contact. |
| 69–82 | The spark fires at 2.3 seconds. Check the gap between the pad and bridge during the blink and gasp, then check the wrist as the fingers open. |
| 87–153 | The hair returns to neutral by frame 106. The hand drops, breathing continues and the smile holds until the next line. |

Run `Automation RunTests FixHim.Character.Wyatt`. The contact check compares a point on the distal finger bone with the moving bridge in the sampled Unreal animation. The arc follows those two anchors after the mesh evaluates, ending by frame 75. Inspect the skinned surface too, since a bone marker cannot detect every intersection. Cancel during the approach, repeat the same view and return from an aside. Confirm there is no late zap, stuck hand or visible flyaway. Only the first flirt response uses this charged gesture.


## 14. Let Wyatt wait for a spark

Choose “Calm looks good on you” in `v4_house`. The second line of `v4_calm` calls `QuietPush`. Both pushes use the same hand solve and copper wrap. The quiet take has its own skeletal sequence, a smaller glasses slide and a different recovery. It uses the neutral hair throughout.

We used Nano Banana 3 (`gemini-nano-banana-3`) for a three-pose study from a neutral gameplay crop, then a front, three-quarter and profile study of the middle pose. The [first prompt](../../../Tools/Art/CharacterRefinement/prompts/Wyatt-QuietStudy.txt) establishes the wait, inspection and return. The [second prompt](../../../Tools/Art/CharacterRefinement/prompts/Wyatt-Inspect.txt) uses the same crop and first study. Keep the index clear of the cheek in the dialogue camera. Check the elbow from the side. Lowering it and turning the pad toward the eyes lets the wrist straighten.

[Three acting beats](../../Attachments/Wyatt/QuietStudy.jpg) · [Inspection from three angles](../../Attachments/Wyatt/Inspect.jpg) · [In-game poses](../../Attachments/Wyatt/QuietPush.jpg)

The fuse box has its own timed spark bursts. The existing `FixComplete` cue in `v4_fix` silences those bursts for the rest of the scene. The save still records the repair at the ending.

Rebuild from the same idle sample and source rig as section 13. These flags select the quiet take in Blender and Unreal.

```sh
"$BLENDER" -b "$SOURCE" --python-exit-code 1 -P Tools/Art/CharacterRefinement/wyatt_gesture.py -- --quiet --action
"$UE" "$PWD/ICanFixHim.uproject" -unattended -nop4 -nosound -nullrhi -run=pythonscript -script="$PWD/Tools/Editor/wyatt_push_glasses.py" -QuietPush
```

The quiet push blends in over 16 frames. A click before contact cancels the spark immediately. The glasses and hair settle over 0.42 seconds. The arm takes 0.8 seconds to return to the underlying dialogue pose. At the start of that release the hand keeps moving along the reach, slowing to a stop over at most eight frames. The body can sample up to four frames farther along the clip, stopping short of an unplayed reaction. Its movement cannot advance the effects.

Try advancing the charged push at frame 42 and the quiet push at frame 18. The hand should rise a little farther, turn and fall in one arc. Repeat just before the bridge contact, during contact and as he studies his finger. After the quiet push reaches frame 42 the first advance lets him finish inspecting his finger under the next line. The second advance releases his arm.

Open `SourceArt/Generated/Wyatt/QuietPush.blend` for the editable arm and glasses action. Check the face in Unreal, where the eye target comes from the animated index pad and the dialogue player controls speech. The bake leaves the idle’s timing and lower body intact. The gesture player blends out by frame 111.

| Frames at 30 fps | Performance check |
| --- | --- |
| 1–30 | The glasses slide 65% of the usual distance. The finger finds the bridge. |
| 31–51 | Lift the rim by frame 42. Narrow the lids briefly, then wait with the pad on the copper. No lift in the hair, zap, flinch or gasp. |
| 51–81 | The wrist turns. Eyes follow the finger before the head tips. The finger clears the cheek, one brow rises and the mouth relaxes. |
| 78–111 | Return to the player with a small asymmetric smile. The hand lowers as the idle takes over. |

Run `FixHim.Character.Wyatt`. Check a slow read, advance before contact, advance while the finger is up and leave the node during the inspection. On the next spoken line the mouth must follow the recorded take. On the alternative choice through `v4_dan`, look for a small fidget followed by a firmer stance. There should be no glasses slide, finger inspection or spark.

## 15. Animate the entrance and goodbye

Start with the existing `Wyatt.blend`, its exported reference skeleton and the first frame of `idle.json`. [The encounter script](../../../Tools/Art/CharacterRefinement/wyatt_scenes.py) uses the same spine, hand grips and elbow poles as [dialogue acting](Wyatt%20body%20poses.md). The actions have complete local translations and rotations on all 80 bones. The root stays at the dialogue mark. Move the pelvis through the jump so that the camera, collision capsule and interaction anchor stay at the mark.

Measure the fuse box in the live character’s local space before blocking the jump. Here the panel sits about 21 cm to screen left, 110 cm behind his stand mark and 180 cm above the floor. Allow room for the plant below it. Use different arcs for the two arms and keep the lead foot planted as the back folds. Solve the hips, knees and ankles again at every sample. Check the sole on the floor and the weight transfer a few frames after touchdown.

| Asset | Local frames at 30 fps | Check |
| --- | --- | --- |
| `A_Wyatt_Arrive` | 0–63 | The head appears near the panel. He tucks one knee, catches himself between 18 and 24, blinks, stands and looks up. Set the full opening expression before showing the mesh. Hold it through the five hidden frames so Unreal can fill its first GPU morph buffer before the facial controls start changing. Wait for the recovery before taking the portrait. |
| `A_Wyatt_Sleeve` | 0–92 | He spots the flame, startles, pats at 37, recoils, presses again at 50 and holds until 55. He checks the cuff before looking back at the player. Carry `RestCaught` through the next narration. |
| `A_Wyatt_Depart` | 0–63 | Ease out of his last dialogue pose. Wave, glance toward the panel, turn, compress and push off. Dissolve only at the far end of the jump. |
| `A_Wyatt_Farewell` | 0–63 | In endings where he disappears after the repair, let him touch his chest, lower his head and look up through a warm fade. A kiss on the same line gets a 45-frame lead. |

On the first visit, `{gesture:Fold}` starts the departure during `v1_end` line index 5. [The fuse box](../../../Source/ICanFixHim/World/FixHimMalady.cpp) takes over the framing as he turns. Its door shuts at 63, pauses and reopens at 82. He says the last “Bye” from inside. On an ordinary exit the wave starts after the dialogue closes. At the end of the story, only the route where he stayed brings him back for another visit.

The [gesture player](../../../Source/ICanFixHim/World/FixHimGesture.cpp) samples the absolute sequence after applying the dialogue pose. Keep its weight at one during physical contacts. The [face player](../../../Source/ICanFixHim/World/FixHimFace.cpp) supplies the blinks and eye direction and lets recorded speech take precedence. The [hunk actor](../../../Source/ICanFixHim/World/FixHimHunk.cpp) controls the reveal, portrait time and teardown. An immediate dismissal also cancels an exit already playing.

### Playing the sleeve reactions

The [expression studies and Unreal frames](Wyatt%20effect%20guides.md#sleeve-expression-guides) show why both the angle and the lid shape matter. In the first version his full eye-wide control lifted the upper edge by about 2.1 mm. Looking down eight degrees took about 1.5 mm away again. At the peak we now retract the upper lid along its existing follow path while keeping the iris down. This gives the raised brows room to read through both lenses. No new face mesh or eye pivot is needed.

* **Find the flame.** Let the eyes start moving on frame 1. Hold `Gasp` from 13 to 25, looking seven degrees across and eight down. On frame 21 the head has turned about 19 degrees from front. Use the sleeve clip for this glance and leave the dialogue target on the player. A second track following the moving forearm used to fight the return.
* **Pat and press.** Partly close the lids on 37, give the smaller flare a shorter gasp on 44 and close both eyes fully on 49–52. The existing blink compensation still closes the seam. Leave incidental blinks until the look back has registered.
* **Get caught.** Release the glance from 65 to 73. Reveal the held `Embarrassed` expression from 67 to 80. Keep the right lip corner higher on the viewer’s left. The blush peaks at 81, independently of the closed smile. Keep `RestCaught` under both opening cards so the head stays up while the arms relax. The ordinary idle and blinks continue. Advancing to speech fades out the sleeve motion and gives the recorded syllables control of his mouth.

### Rebuild and review

Use the Blender and Unreal executables from the glasses pass. Keep the generated `idle.json` alongside the other source samples. Re-export the body and gaze after changing the opening rest or look target. Running the two editor scripts updates only Wyatt’s sequences and materials. Neither script replaces the skeletal mesh, shape keys, speech data or recordings.

```sh
ART=Tools/Art/CharacterRefinement
WYATT="Art Source/Character Art/Faulty Wiring/Studio/Wyatt.blend"
"$BLENDER" -b "$WYATT" --python-exit-code 1 -P "$ART/wyatt_acting.py"
"$BLENDER" -b "$WYATT" --python-exit-code 1 -P "$ART/wyatt_scenes.py" -- --check --action
"$BLENDER" -b "$WYATT" --python-exit-code 1 -P "$ART/wyatt_check_acting.py" -- --encounters
for script in wyatt_encounters wyatt_effects
do
    "$UE" "$PWD/ICanFixHim.uproject" -unattended -nop4 -nosound -nullrhi \
        -run=pythonscript -script="$PWD/Tools/Editor/$script.py"
done
python3 Tools/validate_dialogue.py
```

For a material-only pass, run the following in Unreal’s Python console with the project open. This rebuilds just the cinder, arc and trail. It leaves the character materials and animations untouched.

```python
import runpy
from pathlib import Path
import unreal

project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
runpy.run_path(str(project / "Tools/Editor/wyatt_effects.py"))["effects"]()
```

Inspect `SourceArt/Generated/Wyatt/Encounters.blend`. Each sequence starts at a named marker and the local frame numbers in the table start at zero. The Blender file contains the body keys. Review the facial performance, lighting and effects in the game.

Run `--check` with the current apartment measurements. It samples the two jumps at 120 Hz by interpolating the local bone transforms between the 30 fps keys. It checks the skinned limbs and coat against each other, the floor, and conservative bounds for the open door, plant, stand and TV. The door spans 46.4 by 58 cm and swings 100 degrees in the Rev02 room. If a prop moves, measure it in world space again and update `check_travel`.

Keep the contact points fixed and adjust the ankle path and elbow direction first. The rear boot must clear both the leaves and the table before the knee unfolds. On the way out he needs to spring up before tucking his feet over the plant. Check the hand nearest the TV at full speed. Starting the backswing a frame earlier and letting the wrist lag through the recovery softens the impact. A wide, stationary three-quarter camera makes these problems much easier to see.

The [blend check](../../../Tools/Art/CharacterRefinement/wyatt_check_acting.py) with `--encounters` samples four points in the breathing cycle. It interrupts the sleeve on every interior frame, starts the wave from the preceding grip, and checks the transition into each goodbye. Use `--skips` separately for the rest of the dialogue.

Use the `FixHim.Character.Wyatt` test prefix in Unreal. `WyattEncounters` checks the imported boot, cuff contacts, head angles, gasp, held smile, skip into speech, timed blush, topic returns and all six finger discharges at 24, 30, 60 and 120 fps. Also launch a fresh game without recording and summon Wyatt. A capture can change render timing, and a headless test without a renderer cannot catch a first-frame GPU failure. In the game, advance rapidly through both opening descriptions. The apology must take over without restarting the fire. Reopen the fuse box on the same day. Wyatt repeats the landing and skips the fire.

### Reproduce the contact at game speed

Use a disposable test save. `FixHimNewGame` starts a fresh run. This checks the actual camera through the first choice, with no review camera or dialogue jumps. Screenshots go to `Saved/Screenshots/FixHim`.

```sh
OPEN="wait 1;FixHimNewGame Rosie;wait 9.4;FixHimSkipPodcast;wait 3.25;FixHimTalk wyatt"
SLEEVE="wait 4.52;FixHimAdvance 1;wait 1.08;FixHimShot Pat;wait 2.71;FixHimAdvance 1"
FLIRT="wait .49;FixHimAdvance 3;wait .48;FixHimChoose 1;wait 5.46;FixHimAdvance 1"
SHOTS="wait 4.34"
for i in 1 2 3 4 5 6 7 8
do
    SHOTS="$SHOTS;FixHimShot Finger$i;wait .044"
done
"$UE" "$PWD/ICanFixHim.uproject" -game -RenderOffscreen -windowed \
    -ResX=1280 -ResY=720 -ForceRes -unattended -nop4 -nosplash \
    -Deterministic -FPS=30 -DeterministicAudio \
    -FixHimScript="$OPEN;$SLEEVE;$FLIRT;$SHOTS;wait 1;quit"
```

Verify that the opening narration is visible in the first capture. If the podcast is still running, allow the opening transition to finish before sending the skip. For a fixed-rate motion check at 24 or 60 fps, change `-FPS` and replace `-DeterministicAudio` with `-nosound`. For a real-time audio check, remove all three fixed-rate flags. In this Mac build of UE 5.8 the offline renderer takes its time step at startup. A different video frame rate can produce misleading results on voice-driven gestures.

### Place small effects on moving surfaces

Use the [sleeve, fingertip and fuse-box studies](Wyatt%20effect%20guides.md) to compare the first version, selected Nano Banana guides and revised game frames. Keep the same distance and camera for each pair. In addition to the frontal crop, check the silhouette from a three-quarter view and with the dialogue panel visible.

- **Measure the moving surface.** Find the contact on the skinned mesh at the most compressed frame, then convert it back to a point on the driving bone. For the sleeve, the small singe just above the cream band sits at `(27, 3, 126)` cm in Unreal reference space on `upperarm_l`. Solve a separate right-hand target for each pat. The shoulder moves between frames 37 and 50. Check the gap from the ring finger at each contact and the clear space on the recoil.
- **Drive the flame from the sleeve clip.** [The effects actor](../../../Source/ICanFixHim/World/FixHimPuffFx.cpp) samples the upper arm after bone evaluation. Keep the flame upright as the arm rolls and let the hand occlude the fire. Reduce heat from frames 33 to 37, bring the smaller flame back from 39 to 44, then press it out from 46 to 50. One wisp lifts after the press. Advancing to the apology releases the hand and lowers the light with the gesture.
- **Align the pads before adding the arc.** The original index fingers overlapped on screen with about 2.5 cm between the tips in depth. `check_fingertips` follows vertices 51 and 11253 through the idle and both directions of the `Fidget` to `FidgetRoll` blend. If the mesh changes, measure again and update the two reference positions in [FFingerSpark](../../../Source/ICanFixHim/World/FixHimPuffFx.h). Blender and Unreal use opposite Y signs. The revised maximum gap in this check is 0.123 cm.
- **Trigger on approach.** The first full `Fidget` arms the effect six frames early. Start the filament as the moving index pads get within 7.4 cm. Play its sound once when it first lights. Within 0.6 cm, collapse the arc and fade three motes over 0.15 s. The roll continues with no new strike. Check `v1_flirt` line 1, early advancement, returning from an aside and a repaired control.
- **Anchor the shower to the fixture.** [The fuse box](../../../Source/ICanFixHim/World/FixHimMalady.cpp) holds a glint at the center of the four fuses. It reuses 24 trails. The open, unattended panel uses four, the departure uses ten and the arrival uses the full set. Integrate drag and gravity from each trail's age. Shorten and taper the tail before hiding it. The gentle reopening and the last “Bye” use the glint alone.
- **Check a cold start.** Preload the small effect planes with their actual materials. A shader that becomes ready during the shot can miss the entire spark. Before revealing Wyatt, evaluate the initial morph weights on the main mesh and update its portrait follower. A warm render cache can hide a failure in either mesh. Verify a fresh launch on the GPU as well as the headless automation tests.
- For blush, [the material script](../../../Tools/Editor/wyatt_effects.py) interpolates pre-skinned position to the face pixels. This keeps the tint continuous across UV seams. Multiply the original skin color and preserve its detail. Verify the same expression with `Blush` at 0 and 1 on `MI_Wyatt_Face`. Check both sides in the warm room and during the panel flash. See [dialogue controls](../../04%20Tech/Dialogue%20Format.md#look) for the line curve and Blueprint call.
