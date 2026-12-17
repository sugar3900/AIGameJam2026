---
tags: [art, characters, references]
status: implemented
---
# Reference prompts for character work

[Workflow](Character%20refinement.md) · [Wyatt’s decisions](Wyatt%20walkthrough.md) · [Original prompt files](../../../Tools/Art/CharacterRefinement/prompts/)

Use a reference request to answer one question about a real mesh. Decide which image controls shape, which controls surface finish, and which regions may change. For the next artist, keep the ordered input filenames, full prompt, returned image, model identifier and selection rationale together.

## Before building

1. Start with a neutral view of the existing asset or a clean frame immediately before the action. Use the game camera. Leave the proposed change out of the first input.
2. Ask Nano Banana 3 for alternatives that answer the same question. Review at play size, then inspect contact, anatomy and silhouette up close. Choose what to preserve and name any errors.
3. Feed the chosen direction and source back with specific corrections. Iterate until the revised guide works at the intended scale. For an effect, study its onset, contact and release separately from the pose. A close crop helps when a spark jumps to the wrong finger.
4. Save the guides and decisions before editing the asset. Build on the existing rig. Put the result beside the guide from the same view and compare it in motion. Check attachment against the actual geometry.

See [Wyatt’s sleeve and sparks](Wyatt%20effect%20guides.md) for a worked review. Those studies followed the first implementation and set targets for its revision.

## How the images were made

We used Nano Banana 3 through the Gemini API. The historical request used model ID `gemini-nano-banana-3`, the `generateContent` endpoint, a single user message, inline PNG/JPEG data in reference order and a final text part. The response configuration requested IMAGE. The Python helper used `urllib.request`, `json`, `base64` and `pathlib`. It read `GEMINI_API_KEY` from the environment, sent it in `x-goog-api-key`, recorded the returned model version and token usage, skipped thought parts and saved the first returned image using its MIME type. Keep credentials out of prompts, logs and source control.

The following is the request structure used on this project. Substitute the chosen ratio and size from the table. Use the saved originals for exact comparisons. A repeated request can produce a different image.

```json
{
  "contents": [{
    "role": "user",
    "parts": [
      {"inlineData": {"mimeType": "image/png", "data": "<base64 reference 1>"}},
      {"inlineData": {"mimeType": "image/jpeg", "data": "<base64 reference 2>"}},
      {"text": "<prompt>"}
    ]
  }],
  "generationConfig": {
    "responseModalities": ["IMAGE"],
    "imageConfig": {"aspectRatio": "4:5", "imageSize": "2K"}
  }
}
```

## Prompt archive and input order

The links open the original prompt text. The glasses, C/D, E/F and angle outputs are in [Concepts](../../../Art%20Source/Character%20Art/Faulty%20Wiring/Concepts/). The same letters refer to different studies. Glasses A and face C were independent decisions.

| Study | Inputs in order | Output or decision |
| --- | --- | --- |
| [Eyewear construction](../../../Tools/Art/CharacterRefinement/prompts/Wyatt-Wire-Studies.txt) | Isolated original frame, then face and palette | 3:2, 2K. Three construction alternatives with enlarged joinery. |
| [Fit on the character](../../../Tools/Art/CharacterRefinement/prompts/Wyatt-Wire-Fit.txt) | Construction sheet, original rendered head, front concept | 3:2, 2K. Compare the same head with three rims. Select A. |
| [C](../../../Tools/Art/CharacterRefinement/prompts/C-Expressive-Eyes.txt) and [D](../../../Tools/Art/CharacterRefinement/prompts/D-Full-Polish.txt) | Each received just the [glasses-off source](../../Attachments/Wyatt/glasses-off.png) | 4:5, 2K. Keep C’s face and D’s curl finish. |
| [E](../../../Tools/Art/CharacterRefinement/prompts/E-Wyatt-Copper.txt) | C as identity, D as hair donor, rough source for wire placement | 4:5, 2K. Combine selected features. |
| [F](../../../Tools/Art/CharacterRefinement/prompts/F-Wyatt-Cloth-Wiring.txt) | E alone | 4:5, 2K. Limit the change to the jaw leads and cable neck. |
| [Matched camera example](../../../Tools/Art/CharacterRefinement/prompts/01-Left-45.txt) | Actual render of the requested angle, then F | 4:5, 2K. One output per camera. Replace both orientation cues when changing views. |
| [Unlit base color](../../../Tools/Art/CharacterRefinement/prompts/Unlit.txt) | Each approved color view separately | 4:5, 2K. One pigment estimate per camera. [Registration and transfer](Projection%20painting.md). |
| [Lid construction](../../../Tools/Art/CharacterRefinement/prompts/Lids.txt) | Approved eye appearance and matching crop of the visible eye | 3:4, 2K. Three stacked clay views with the inner corner on image right. |
| [Expression sheet](../../../Tools/Art/CharacterRefinement/prompts/Expressions.txt) | Only the [neutral render](../../Attachments/Wyatt/neutral.png) | 3:4, 4K. Three columns and four rows of square tiles. Read left to right. |
| [Closed-teeth smile](../../../Tools/Art/CharacterRefinement/prompts/FullSmile.txt) | The same neutral render | 1:1, 2K. One specific pose. The Blender version won the side-by-side review. |

## Reusable briefs

Choose the brief that isolates the current uncertainty. Replace the bracketed terms and remove irrelevant directions.

### Material construction or accessory

> Image 1 fixes the size, attachment points and silhouette of [part]. Image 2 fixes the character’s palette and proportions. Show three wearable constructions using [material]. Keep the opening, fit and scale identical. Vary [one construction choice] in each row. Place a magnified detail of the join beside each version. Show how the parts meet and where light passes through. Label only A, B and C.

Review the winner on the actual character. Check silhouette, local thickness, attachment and obstruction of other features.

### Local repair and camera match

> Edit image 1 in place. Preserve [identity anchors], lens, crop, scale, background and pose. Image 2 provides only [finish or donor region]. Change only [bounded area]. Match [physical detail]. In this view [screen direction, visible side and expected occlusion]. Keep [landmarks] fixed. Return one image at image 1’s angle with no labels.

Overlay the first image. Reject an extra visible eye in a profile, a mirrored hand, a shifted joint or a different camera. Repeated discrepancies across real angles are stronger evidence than one attractive output.

### Pigment, including an isolated part

> Return the exact input view as unlit sRGB base color. Preserve the silhouette, surface markings, local color, UV-relevant landmarks and framing. Remove cast shadows, ambient occlusion, specular highlights, rim lighting and directional gradients. Preserve [fibers, freckles or veins]. Keep the background uniform. Add no details or outlines.

When another object obscures the pigment, first render the target piece alone with the original camera. If clean paint is still missing, use that render for geometry and a second reference for pigment. Inspect the unlit result against the isolated silhouette before transfer.

### Contact and deformation

> Show only [joint or feature] from the same fixed camera in three aligned panels. Use a single matte clay material with soft raking light. Panel 1 shows [released position], panel 2 [halfway], panel 3 [exact contact]. Anchor [landmarks]. Show thickness, compression and where the fold disappears. No painted creases, text or extra objects.

A useful wrist study might show relaxed fingers, partial curl and a closed grip around a fixed handle. Choose a second view if the first hides the contact surface.

### Performance

> Use this neutral render as the sole source. Keep camera, lighting, anatomy and costume identical. Produce [rows and columns] equal tiles. In reading order show [brief observable cue per pose]. Keep [side and gaze cues] exact. Change only the performance. No captions or extra characters.

Separate intent from visible cues. For a flirty wink specify which eye closes, where the other looks, which brow lifts and which corner rises. For a closed-teeth smile specify a shut jaw, parted lips, upper teeth visible, little lower tooth exposure and lifted corners. Test those cues on the rig before deciding which variation to keep.
