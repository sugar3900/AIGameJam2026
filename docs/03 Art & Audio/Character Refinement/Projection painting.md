---
tags: [art, characters, textures, blender, unreal]
status: implemented
---
# Projecting unlit reference views onto a rigged mesh

[Character refinement](Character%20refinement.md) · [Wyatt walkthrough](Wyatt%20walkthrough.md) · [Reference prompts](Reference%20prompts.md)

A finished portrait contains pigment, lighting, occlusion and invented detail. We used the lit version to locate shapes, an unlit version to recover pigment, and the actual triangles to decide where the pigment belongs. The mesh and its UVs determine the output. This procedure describes the Wyatt bake in enough detail to adapt it to a new patch. Its masks and landmark coordinates need fitting to that patch.

| Unlit input, reduced for review | Blender render after material separation |
| --- | --- |
| ![Unlit estimate with residual shading](../../Attachments/Wyatt/unlit.jpg) | ![Face and raised cloth cables under studio light](../../Attachments/Wyatt/wiring.jpg) |

## 1. Capture three related images per view

- **R** is a lit render of the current model. Hide removable obstructions such as glasses. Include occluders that will remain visible, such as raised wiring, in depth tests.
- **C** is the matching approved concept. Give the actual camera render first and the approved front as the finish reference. Inspect pose drift at eye corners, nose, mouth and silhouette.
- **U** is the unlit edit of C. Ask for the same frame with baked shadows, highlights, ambient occlusion and glints removed. Keep the original resolution. Reject shifts that change which surface is visible. Treat residual lighting as contamination.

On Wyatt, the front was orthographic, centered at `(0, 0, 162)` with vertical span 39.8 cm. We center-cropped the front to 4:5 before registration. The other views centered on `(0, 0, 161.7)` with span 42.2 cm. Camera yaw/pitch pairs in degrees were `(45, 0)`, `(-45, 0)`, `(90, 0)`, `(-90, 0)`, `(0, 24)` and `(0, -21)`. Positive yaw puts the camera on +X and the nose points toward screen left. Do a landmark overlay before trusting a sign convention.

## 2. Check texel density at the feature

The source already had 4096² textures shared across the model. The first unlit transfer used a 3072² shared portrait atlas. We measured lengths across selected features by mapping a line of front-view pixels through the visible triangles into UV space, accumulating local lengths within each triangle. Separate face and hair atlases gave the features more space.

| Sample from the front | Shared 3072², approximate texels | Separate 4096², approximate texels | Unlit source, approximate pixels |
| --- | ---: | ---: | ---: |
| Mouth width | 143 | 665 | 267 |
| Lip height | 30 | 168 | 75 |
| Brow segment | 77 | 522 | 179 |
| Curl segment | 116 | 367 | 239 |
| Iris diameter | 39 | 159 | 77 |

These measurements came from the pre-surgery projection stage. The destination can hold more samples than the reference supplies. That spare capacity helps with later painting and close-ups. It cannot recover absent information. If the target has enough texels and detail is still soft, inspect registration, resampling and averaging.

| Shared portrait atlas | Separate face atlas |
| --- | --- |
| ![Mouth at the shared atlas stage](../../Attachments/Wyatt/mouth3k.jpg) | ![Mouth after repacking and projecting again](../../Attachments/Wyatt/mouth4k.jpg) |

## 3. Preserve the mesh correspondence

In Blender, keep the body’s original UV set. Make a second layer, `Portrait`, and address it explicitly in the shader. Separate the face and hair by material before they need to become independent objects. Export the following arrays in **one triangulation order**. Keep the same space and pose for the rendered and exported surfaces.

| Data | Reason |
| --- | --- |
| Vertex positions, triangle vertex IDs, original polygon IDs and triangle loop IDs | Recover positions and map triangles back to the authoring mesh. |
| Three corner normals and UVs per triangle, original loop UVs | Preserve shading splits and both sides of a UV seam. |
| Source and destination UVs, material selection, connected components | Sample prior paint, assign new maps and isolate eyes, brows, skin and curls. |
| Other visible meshes in the same coordinates | Block projection through cables, bangs, straps or hands. |

Use Blender’s `calc_loop_triangles()`, `loop_triangles`, `corner_normals` and `uv_layers[name].data`. Wyatt’s wiring shared the body transform. For objects with different transforms, convert points to a common space and use the inverse transpose for normals. If topology changes, recompute correspondence and visibility before reusing indices.

For Wyatt we classified hair using material information, roughness samples, connectivity and hand corrections near the fringe. We fixed folded brow UVs, repacked charts with xatlas, allowed rotation, requested bilinear padding and checked for overlap, degenerate triangles and inconsistent loop assignments. Verify the final islands at the delivered size, including mip padding. Keep direction data separate from the paint UV when rotating charts.

## 4. Align the images without throwing away fine detail

The registration grid was **960 × 1200**. We generated smoothed displacement fields with OpenCV DIS optical flow using medium quality, finest scale 1 and patch size 14. Grayscale input included local contrast enhancement. The first field followed shape changes from render to concept. The second followed the smaller shifts from concept to unlit paint.

```text
p                 = pixel on the render grid
d1                = flow(R, C)
d2                = flow(C, U)
warp(p)           = d1(p) + sample(d2, p + d1(p))
unlit_grid_pixel  = p + warp(p)
native_pixel      = (unlit_grid_pixel + 0.5) * native_size / grid_size - 0.5
```

Sample the second field at the **displaced** location. Check the aligned image against R, especially eyelids, lip corners, nostrils, wiring boundaries and the edge of the fringe. Wyatt needed a local correction around the front eye rims. Optical flow can slide across similar colors or invent matches behind an obstruction. Mask these regions, correct landmarks locally or retain the old paint.

## 5. Project and resolve visibility

We ran the projection in an Unreal Python commandlet. It used Unreal rotations, NumPy, SciPy, OpenCV and a small CPU triangle rasterizer loaded through `ctypes`. It read exported arrays and wrote PNGs. No game package needed to change.

For the historical cameras, convert Unreal basis vectors to Blender coordinates by swapping X and Y. Build the Unreal rotation with negative yaw and pitch. Use rows `right, -up, -forward` after conversion. For world point `P`, center `C`, image size `W,H` and vertical span `S`, transform `q = basis @ (P - C)`. The grid position is `q.xy * H/S + (W/2 - 0.5, H/2 - 0.5)`. Larger `q.z` is nearer. A new Blender-only workflow can use the saved camera matrices directly.

1. For every view, rasterize the character and occluders. At each image pixel retain the nearest depth, triangle ID and barycentric coordinates. Feather abrupt depth changes. Wyatt flagged local depth jumps above 0.31 cm and faded over 14 grid pixels.
2. Rasterize the destination UV triangles at 4096², converting `(u,v)` to `(u*4096 - 0.5, (1-v)*4096 - 0.5)`. For each occupied texel, interpolate the 3D point, normalized corner normal and old UV. Sample the old color and surface maps first.
3. Project that point into every camera. Reject off-image samples, backfaces, grazing normals and occluded points. Wyatt used `dot(normal, toward_camera) > 0.12` and `-0.45 < nearest_depth - point_depth < 0.19` in centimeters, with soft falloff inside the interval. Retune these for scale, depth resolution and surface thickness.
4. At surviving pixels sample the displacement, map into native U and read the color with cubic interpolation. Favor the front for eyes, brows, nose and mouth. Use oblique views for temples, ears and side curls. Downweight foreground edges. Reject cable, skin and hair colors that cross their regional masks.
5. Keep broad pigment and fine texture separate. Wyatt used a Gaussian blur of 2.3 native pixels to isolate a high-frequency residual and a broad blur of 10 grid pixels to reduce inconsistent large highlights. Blend middle frequencies with `score^1.55` and detail with `score^4`, normalizing each sum separately. Stronger preference for one sharp view prevents doubled hairs and softened pores.
6. Fade back to the previous map where confidence is low. Fill gutters from the nearest covered texels using a distance transform. Process in strips if memory is tight. Wyatt used 192 rows at a time.

**Coverage is a diagnostic.** At this bake, 3,326,453 of 9,248,765 occupied face texels and 4,718,674 of 8,106,371 occupied hair texels exceeded the source-score threshold of 0.025. The rest could use previous paint or a controlled blend. Exposed UV area and trusted new pigment are different measurements.

## 6. Finish specialty surfaces separately

- **Eyes.** Render only the eye surfaces from the same camera. Inspect coverage before commissioning another image. Wyatt’s open caps retained the amber design. We rebuilt the radial pattern at destination resolution and later sampled visible iris fibers from the unlit reference in polar coordinates, extending them beneath the lid. Preserve pupil centers, limbal falloff and warm sclera. Put the moving glint in the shader. If the pigment cannot be recovered, use an isolated render plus the concept to make a registered eye-only reference and unlight it.
- **Lids.** Give the skin exposed at closure its own UV footprint. Paint from the relaxed closed surface, remove the open-eye crease from pigment and inspect intermediate positions for stretching.
- **Cables.** Keep the repeating weave UV out of the camera bake. Its repeating cells represent different locations on the character. A camera-space shadow or a single face feature would repeat down the entire lead.
- **Surface maps.** Wyatt’s color maps are sRGB. Surface maps are Non-Color with roughness in R, bump height in G and cable metallic in B. Reference fibers provided limited height and roughness variation under masks. Keep highlights and shadows out of those channels. Document each channel for the destination shader.

## 7. Verify the transfer

Re-render R with emission only, then with opposite key lights and a rim. Examine a registered difference or flicker between before and after. Check seams on both sides, shadows behind removed accessories, moving glints, exposed skin at closure, minified textures and foreshortened edges. A sharp map with a forked lid in clay needs a mesh repair. A clean clay lid with two painted margins needs a registration or paint repair.

### Historical execution boundary

The original work used Blender 5.2.3, an external Python 3.12 environment for preparation and Unreal’s embedded Python 3.11.8 for the commandlet. The external preparation environment contained NumPy 2.5.5, SciPy 1.18.1, OpenCV 5.1.0 and xatlas 0.0.11. Native libraries must match their host interpreter and platform. We loaded the commandlet dependencies from a separate Python 3.11 directory. The command shape below documents the interface for a new bake script. Supply your own paths and the new region’s arrays and masks.

```sh
"$UE_EDITOR" "$PWD/ICanFixHim.uproject" -run=pythonscript \
  -script="$BAKE_SCRIPT" -nullrhi -unattended -NoSplash -nosound -NoP4 \
  -stdout -FullStdOutLogOutput
```

The historical files were `Portrait4K/Work/extract.py`, `pack.py`, `ue.py`, `project.py`, `raster.cpp` and `apply.py` under the local `Saved/WyattReview` directory. They used intermediate mesh indices, masks, files and a native library from that stage. The current source has since been edited. Use the procedure above to generate fresh inputs before applying it to another asset.
