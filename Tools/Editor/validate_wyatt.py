"""Verify the saved Studio mesh in a fresh editor process after import."""

import json
from pathlib import Path

import unreal as u


def log(*a):
    u.log("WY " + " ".join(map(str, a)))


D = "/Game/ICanFixHim/Characters/FaultyWiring"
E = u.EditorAssetLibrary
L = u.MaterialEditingLibrary
root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "SourceArt/Generated/Wyatt"
manifest = json.loads((root / "model.json").read_text())
old = E.load_asset(D + "/SK_FaultyWiring")
m = E.load_asset(D + "/Studio/SK_Wyatt")
idle = E.load_asset(D + "/A_FaultyWiring_Idle")
assert (
    old.get_editor_property("skeleton")
    == m.get_editor_property("skeleton")
    == idle.get_editor_property("skeleton")
)
sub = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
log("lods", [sub.get_num_verts(m, i) for i in range(sub.get_lod_count(m))])
log(sub.get_lod_build_settings(m, 0).export_text())
assert set(map(str, m.get_all_morph_target_names())) == set(manifest["morphs"])
assert sub.get_lod_count(m) == 3 and len(m.get_editor_property("materials")) == 6
for index in range(3):
    settings = sub.get_lod_build_settings(m, index)
    assert settings.use_full_precision_u_vs and not settings.recompute_normals
    if index:
        assert 0 < sub.get_num_verts(m, index) < sub.get_num_verts(m, index - 1)


def ref(mesh):
    c = u.new_object(u.SkeletalMeshComponent)
    c.set_skeletal_mesh_asset(mesh)
    result = {}
    for i in range(c.get_num_bones()):
        t = c.get_ref_pose_transform(i)
        result[str(c.get_bone_name(i))] = (
            str(c.get_parent_bone(c.get_bone_name(i))),
            t.translation.to_tuple(),
            t.rotation.to_tuple(),
            t.scale3d.to_tuple(),
        )
    return result


a, b = ref(old), ref(m)
log("counts", len(a), len(b), a.keys() ^ b.keys())
assert a.keys() == b.keys() and len(a) == 80


def diff(x, y, sign=1):
    return max(abs(i - sign * j) for i, j in zip(x, y))


errs = []
for k, (p, t, q, s) in a.items():
    pp, tt, qq, ss = b[k]
    assert p == pp
    errs.append((diff(t, tt), min(diff(q, qq), diff(q, qq, -1)), diff(s, ss)))
maxima = list(map(max, zip(*errs)))
log("max translation rotation scale component diff", maxima)
assert max(maxima) < 0.001
for slot in m.get_editor_property("materials"):
    region = str(slot.material_slot_name).split("_")[-1]
    mi = slot.material_interface
    if region == "Flyaways":
        assert mi.get_editor_property("parent") == E.load_asset(D + "/Studio/MI_Wyatt_Hair")
        assert L.get_material_instance_scalar_parameter_value(mi, "Dissolve") == 0
        log(region, "hidden by default")
        continue
    assert mi.get_editor_property("parent").get_editor_property("used_with_morph_targets")
    assert L.get_material_instance_scalar_parameter_value(mi, "Dissolve") == 1
    assert mi.get_name() == "MI_Wyatt_" + region
    if region == "Trim":
        assert "ToothLight" in map(str, L.get_scalar_parameter_names(mi.get_editor_property("parent")))
        assert L.get_material_instance_scalar_parameter_value(mi, "ToothLight") == 1.0
    for param, name in json.loads((root / "textures.json").read_text())[region].items():
        tex = L.get_material_instance_texture_parameter_value(mi, param)
        assert tex.get_name() == name and tex.get_editor_property("srgb") == (param == "BaseColor"), name
    log(region, "Dissolve", L.get_material_instance_scalar_parameter_value(mi, "Dissolve"))
log("Verified", m.get_bounds())
