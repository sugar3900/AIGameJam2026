"""Build the game FBX from Wyatt.blend in a disposable background Blender process."""

import json
import os
import re
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wyatt_accessories import controls
from wyatt_flyaways import GUIDES, bake_wisps, check_attachments

OUT = HERE.parents[2] / "SourceArt/Generated/Wyatt"
OUT.mkdir(exist_ok=True, parents=True)
level = int(os.environ.get("WYATT_LOD", "0"))
assert level in (0, 1, 2)
suffix = f"_LOD{level}" if level else ""
scene = bpy.context.scene
main = scene.objects["Wyatt"]
arm = main.parent
assert arm.name == "Armature" and len(arm.data.bones) == 80
assert abs(scene.unit_settings.scale_length - 0.01) < 0.00001
parts = [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
slots = {
    key: bpy.data.materials.new("Wyatt_" + key)
    for key in ("Cloth", "Face", "Hair", "Cable", "Trim", "Flyaways")
}
maps = {
    "Wardrobe.png": "Cloth",
    "Wyatt - Face Color.png": "Face",
    "Wyatt - Hair Color.png": "Hair",
    "Loom - Insulation.png": "Cable",
}
palette = {}
counts = {}


def target(name):
    return re.sub(r"\W+", "_", name)


def sample_poses():
    # Record actual driver outputs, including eyelid compensation and signed gaze terms.
    weights = {}
    poses = json.loads((HERE / "wyatt_poses.json").read_text())
    assert poses["Neutral"] == {}
    for name, pose in [*poses.items(), ("Neutral", {})]:
        keys = main.data.shape_keys.key_blocks
        for key in keys:
            if key.name.startswith(("eye", "brow", "mouth", "jaw")):
                key.value = pose.get(key.name, 0)
        for prop in ("Gaze X", "Gaze Z"):
            main[prop] = float(pose.get(prop, 0))
        main.update_tag()
        bpy.context.view_layer.update()
        weights[name] = {target(k.name): k.value for k in list(keys)[1:] if k.value}
    assert not weights["Neutral"]
    return weights


def get_coords(points):
    arr = np.empty(3 * len(points), "f")
    points.foreach_get("co", arr)
    return arr


def simplify(ob, ratio):
    # Carry each morph as a point attribute through exactly the same edge collapses.
    mesh = ob.data
    names = []
    if mesh.shape_keys:
        for key in list(mesh.shape_keys.key_blocks)[1:]:
            assert key.relative_key == mesh.shape_keys.key_blocks[0]
            attr = mesh.attributes.new("delta_" + str(len(names)), "FLOAT_VECTOR", "POINT")
            attr.data.foreach_set("vector", get_coords(key.data) - get_coords(mesh.vertices))
            names.append((attr.name, key.name))
        ob.shape_key_clear()
    mod = ob.modifiers.new("Reduce", "DECIMATE")
    mod.ratio = ratio
    if ob == main:
        group = ob.vertex_groups.new(name="Protect portrait")
        group.add([v.index for v in mesh.vertices if v.co.z < 150], 1, "REPLACE")
        mod.vertex_group = group.name
        mod.vertex_group_factor = 12

    if ob.name == "Wyatt • Hair":
        # Leave the attachment vertices in place on the lower detail meshes.
        pins = {guide[0] for guide in GUIDES}
        group = ob.vertex_groups.new(name="Preserve curl anchors")
        group.add([v.index for v in mesh.vertices if v.index not in pins], 1, "REPLACE")
        mod.vertex_group = group.name
        mod.vertex_group_factor = 100

    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if names:
        ob.shape_key_add(name="Basis", from_mix=False)
        base = get_coords(mesh.vertices)
        for name, morph in names:
            attr = mesh.attributes[name]
            diff = np.empty_like(base)
            attr.data.foreach_get("vector", diff)
            ob.shape_key_add(name=morph, from_mix=False).data.foreach_set("co", base + diff)
            mesh.attributes.remove(attr)


def surface(mat):
    nodes = mat.node_tree.nodes
    for node in nodes:
        if node.type == "TEX_IMAGE" and node.image.name in maps:
            channel = maps[node.image.name]
            uv = next(n.uv_map for n in nodes if n.type == "UVMAP")
            return channel, uv
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    palette[mat.name] = [
        *shader.inputs["Base Color"].default_value[:3],
        shader.inputs["Roughness"].default_value,
        shader.inputs["Metallic"].default_value,
    ]
    return "Trim", list(palette).index(mat.name)


def assign_uv(mesh):
    # Flatten material-specific UV channels onto UV0. Give the trim swatches
    # a continuous projection so adjacent triangles share vertices.
    surfaces = [surface(mat) for mat in mesh.materials]
    uv = np.empty((len(mesh.loops), 2), "f")
    xyz = get_coords(mesh.vertices).reshape(-1, 3)
    plane = xyz @ np.array([[0.73, -0.24], [0.26, 0.91], [0.56, -0.43]])
    plane = 0.62 * ((plane - plane.min(axis=0)) / np.maximum(np.ptp(plane, axis=0), 0.01) - 0.5)
    for poly in mesh.polygons:
        channel, lookup = surfaces[poly.material_index]
        if channel == "Trim":
            cx, cy = lookup % 8 + 0.5, lookup // 8 + 0.5
            for loop in poly.loop_indices:
                uv[loop] = (plane[mesh.loops[loop].vertex_index] + [cx, cy]) / 8
        else:
            src = mesh.uv_layers[lookup].data
            for loop in poly.loop_indices:
                uv[loop] = src[loop].uv
    for layer in list(mesh.uv_layers)[::-1]:
        mesh.uv_layers.remove(layer)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    for i, (channel, _) in enumerate(surfaces):
        mesh.materials[i] = slots[channel]


def stabilize_waist(ob):
    """Bind the shirt hem, trim, and front waistband together in the retargeted idle."""

    def smooth(t):
        t = min(max(t, 0.0), 1.0)
        return t * t * (3 - 2 * t)

    groups = ob.vertex_groups
    for v in ob.data.vertices:
        x, y, z = v.co
        if not (-15 < y < -7 and 87 < z < 108 and abs(x) < 13):
            continue
        blend = smooth((13 - abs(x)) / 5) * smooth((z - 87) / 8) * smooth((108 - z) / 6)
        spine = 0.13 + 0.20 * smooth((z - 95) / 10)
        desired = {"pelvis": 1 - spine, "spine_01": spine}
        values = {groups[g.group].name: g.weight * (1 - blend) for g in v.groups}
        for key, value in desired.items():
            values[key] = values.get(key, 0) + value * blend
        for name, weight in values.items():
            if weight < 0.000001:
                groups[name].remove([v.index])
            else:
                groups[name].add([v.index], weight, "REPLACE")


presets = sample_poses()
hair = scene.objects["Wyatt • Hair"]
controls(hair)
wisps = bake_wisps(hair, level)
parts.append(wisps)
for ob in parts:
    mesh = ob.data
    if ob == main or ob.name == "Wyatt • Shirt placket":
        stabilize_waist(ob)
    before = len(mesh.loop_triangles)
    if mesh.shape_keys:
        mesh.shape_keys.animation_data_clear()
    if ob.name == "Glasses":
        # Fully opaque material slots would occlude the eyes. Retain rims and pads.
        bm = bmesh.new()
        bm.from_mesh(mesh)
        lenses = [f for f in bm.faces if mesh.materials[f.material_index].name == "A | Clear optics"]
        assert lenses
        bmesh.ops.delete(bm, geom=lenses, context="FACES")
        bm.to_mesh(mesh)
        bm.free()
    if ob != hair:
        controls(ob)
    # Screen-space priorities differ sharply by part. Keep the full face and
    # eyewear at dialogue distance, then reduce less visible strands first.
    ratios = {
        "Forearm": (0.34, 0.17, 0.09),
        "Calf": (0.30, 0.15, 0.078),
        "Wiring": (0.42, 0.19, 0.10),
        "Glasses": (0.48, 0.29, 0.19),
        "Brow fibers": (0.42, 0.17, 0.09),
        "Lashes": (0.5, 0.22, 0.12),
        "Shirt placket": (0.55, 0.33, 0.20),
        "Lace eyelets": (0.44, 0.16, 0.09),
        "Nails": (0.68, 0.4, 0.24),
        "Hair": (1, 0.59, 0.31),
        "Teeth": (1, 0.39, 0.22),
        "Tongue": (1, 0.47, 0.24),
        "Inner corner": (1, 0.49, 0.26),
        "Waterline": (1, 0.64, 0.44),
        "Wyatt": (1, 0.67, 0.43),
    }
    for prefix, tiers in ratios.items():
        if ob.name.split(" • ")[-1].startswith(prefix):
            if tiers[level] < 1:
                simplify(ob, tiers[level])
            break
    counts[ob.name] = [before, len(mesh.loop_triangles)]
    assign_uv(mesh)
    if ob == wisps:
        mesh.materials[0] = slots["Flyaways"]

check_attachments(hair, wisps, level)

# Matching names merge jaw, lash, brow and lid deltas into one target per control.
bpy.ops.object.select_all(action="DESELECT")
for ob in parts:
    ob.select_set(True)
bpy.context.view_layer.objects.active = main
bpy.ops.object.join()
mesh = main.data
bpy.ops.object.material_slot_remove_unused()
for key in mesh.shape_keys.key_blocks:
    key.name = target(key.name)
names = list(mesh.shape_keys.key_blocks.keys())[1:]
assert len(set(names)) == 49 and len(mesh.materials) == 6
assert all(set(weights) <= set(names) for weights in presets.values())
assert len(mesh.uv_layers) == 1 and len(palette) <= 64
for group in list(main.vertex_groups)[::-1]:
    if group.name not in arm.data.bones:
        main.vertex_groups.remove(group)
assert max(abs(sum(g.weight for g in v.groups) - 1) for v in mesh.vertices) < 0.001
if level:
    assert list(palette) == list(json.loads((OUT / "model.json").read_text())["palette"])
for image in [] if level else bpy.data.images:
    if image.name in maps or image.name in (
        "Weft.png",
        "Wyatt - Face Surface.png",
        "Wyatt - Hair Surface.png",
        "Loom - Surface.png",
    ):
        (OUT / image.name).write_bytes(image.packed_file.data)
(OUT / f"model{suffix}.json").write_text(
    json.dumps(
        {"parts": counts, "morphs": names, "presets": presets, "palette": palette, "maps": maps}, indent=2
    )
)
arm.select_set(True)
bpy.ops.export_scene.fbx(
    filepath=str(OUT / f"Wyatt{suffix}.fbx"),
    use_selection=True,
    bake_anim=False,
    axis_forward="-Z",
    axis_up="Y",
    mesh_smooth_type="FACE",
    path_mode="STRIP",
    use_mesh_modifiers=False,
    add_leaf_bones=False,
    object_types={"MESH", "ARMATURE"},
)
print("Exported", len(mesh.loop_triangles), "triangles", names, mesh.materials.keys())
