---
tags: [art, characters, review]
status: draft
---
# Character pass template

Copy this page into the character’s notes. Use one copy per region or repair. [Workflow](Character%20refinement.md) · [Worked example](Wyatt%20walkthrough.md)

## Brief and source

| Record | Fill in |
| --- | --- |
| Character, part, side and owner | |
| Intended shot and required motion | |
| Defect visible in that shot | |
| Identity cues, proportions and attachments to preserve | |
| Approved source path, revision and rollback copy | |
| Units, axes, transforms and working application versions | |
| Rig, rest matrices, keys, drivers, actions and weight baseline | |
| UV sets, materials, map sizes, color spaces and channel meanings | |
| Acceptance test and tolerances in physical units or screen pixels | |

## Diagnosis and references

- [ ] Save a neutral capture and a failing pose. Retain camera transforms, crop, frame, light and visibility settings.
- [ ] Compare lit, emission, clay and edge views. Hide and isolate neighboring parts.
- [ ] Test a single parent joint. Record the observed drift and the effect of a temporary weight correction.
- [ ] Decide whether the defect comes from paint, normals, material, structure, skinning or the motion path.

- [ ] Generate Nano Banana 3 alternatives from the neutral or pre-action view. Give each new effect its own study.
- [ ] Inspect the first images and send the selected direction back with specific corrections. Record the refined target and any generated errors before starting the build.

| Evidence or reference | Ordered inputs, prompt and model | Keep | Reject or refit |
| --- | --- | --- | --- |
| Original | | | |
| First study and reason for selection | | | |
| Revised guide and corrections | | | |
| Matched views | | | |
| Pigment or contact study | | | |

## Implementation

| Decision | Record |
| --- | --- |
| First side, smallest test and approval | |
| Fixed boundary and vertex, face and loop correspondence | |
| Geometry added, retained or removed | |
| Weight transfer and attachment rules | |
| Texels across the feature, views used, masks, rejected samples and fallback paint | |
| Contact, midpoint and released shapes | |
| Public controls, ranges, driver formulas and follower objects | |
| Scripts, parameters, versions, input paths and reproducible commands | |

## Review log

| Test | Expected | Observed and evidence | Remaining action |
| --- | --- | --- | --- |
| Neutral and silhouette from all relevant angles | | | |
| Opposite key lights, rim, emission and close crop | | | |
| Attachment on, off and isolated | | | |
| Joint extremes, half and quarter poses | | | |
| Mixed controls and interpolated frames | | | |
| Seam gaps, allowed contacts and unexpected intersections | | | |
| UVs, winding, normals, weights and rest-pose comparison | | | |
| Reopened source, packed images, drivers and actions | | | |
| Chosen guide beside the matching game frame, including effect onset, contact and release | | | |
| Intended camera distance and motion playback | | | |
| Isolated engine import, materials, LODs and performance | | | |

## Handoff

- **Decision and reviewer** —
- **Approved neutral source and revision** —
- **Review scene, renders, motion clip and presets** —
- **Changed controls or compatibility concerns** —
- **Untested combinations, outstanding issues and engine status** —
- **Reusable method and character-specific exceptions** —

Store durable references alongside the project notes or source art. Keep large working caches in scratch space. A future checkout should still have the chosen inputs, decision, instructions and approved output.
