"""Import only the generated Wyatt variant into FaultyWiring/Studio, sharing the existing skeleton."""

import json
import sys
from pathlib import Path

import unreal as u

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wyatt_effects import face_material, panel_reveal

E = u.EditorAssetLibrary
A = u.AssetToolsHelpers.get_asset_tools()
L = u.MaterialEditingLibrary
D = "/Game/ICanFixHim/Characters/FaultyWiring"
dst = D + "/Studio"
root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "SourceArt/Generated/Wyatt"
manifest = json.loads((root / "model.json").read_text())
skel = E.load_asset(D + "/SK_FaultyWiring_Skeleton")
sub = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)


def log(*args):
    u.log("WY " + " ".join(map(str, args)))


def save(asset):
    if not E.save_loaded_asset(asset, False):
        raise RuntimeError(f"Could not save {asset}")


def build():
    pipe = u.InterchangeGenericAssetsPipeline()
    common = pipe.get_editor_property("common_skeletal_meshes_and_animations_properties")
    common.set_editor_property("try_auto_select_skeleton", False)
    common.set_editor_property("skeleton", skel)
    common.set_editor_property("use_t0_as_ref_pose", True)
    cfg = pipe.get_editor_property("common_meshes_properties")
    cfg.set_editor_property("force_all_mesh_as_type", u.InterchangeForceMeshType.IFMT_SKELETAL_MESH)
    cfg.set_editor_properties({"recompute_normals": False, "use_full_precision_u_vs": True})
    mesh = pipe.get_editor_property("mesh_pipeline")
    mesh.set_editor_properties(
        {
            "create_physics_asset": False,
            "import_static_meshes": False,
            "import_morph_targets": True,
            "morph_threshold_position": 0.0001,
        }
    )
    pipe.get_editor_property("animation_pipeline").set_editor_property("import_animations", False)
    mat = pipe.get_editor_property("material_pipeline")
    mat.set_editor_property("import_materials", False)
    mat.get_editor_property("texture_pipeline").set_editor_property("import_textures", False)
    params = u.ImportAssetParameters()
    params.set_editor_properties(
        {
            "is_automated": True,
            "replace_existing": True,
            "destination_name": "SK_Wyatt",
            "override_pipelines": [u.SoftObjectPath(pipe.get_path_name())],
        }
    )
    mgr = u.InterchangeManager.get_interchange_manager_scripted()
    if not mgr.import_asset(dst, u.InterchangeManager.create_source_data(str(root / "Wyatt.fbx")), params):
        raise RuntimeError("Wyatt FBX import failed")

    m = E.load_asset(dst + "/SK_Wyatt")
    assert m.get_editor_property("skeleton") == skel
    assert set(map(str, m.get_all_morph_target_names())) == set(manifest["morphs"])
    configure(m)
    return m


def configure(m):
    settings = sub.get_lod_build_settings(m, 0)
    settings.set_editor_properties({"recompute_normals": False, "use_full_precision_u_vs": True})
    sub.set_lod_build_settings(m, 0, settings)
    # The generic reducer spends most of the budget on the weave. These
    # part-specific reductions keep the glasses, eyes, cuffs and buttons.
    for level in (1, 2):
        src = root / f"Wyatt_LOD{level}.fbx"
        if sub.import_lod(m, level, str(src)) != level:
            raise RuntimeError(f"Could not import {src}")
    log("lods", [sub.get_num_verts(m, i) for i in range(sub.get_lod_count(m))])
    log(sub.get_lod_build_settings(m, 0).export_text())
    return m


def parent_material():
    path = dst + "/M_Wyatt"
    parent = (
        E.load_asset(path)
        if E.does_asset_exist(path)
        else E.duplicate_asset("/Game/ICanFixHim/Materials/M_Hunk_Cel", path)
    )
    parent.set_editor_property("used_with_morph_targets", True)
    L.recompile_material(parent)
    save(parent)
    return parent


def trim_material(parent):
    """Keep the reveal graph and restrict mouth shadow to the two ivory cells."""
    path = dst + "/M_Wyatt_Trim"
    palette = list(manifest["palette"])
    # The exporter packs eight cells per row, with V flipped on FBX import.
    assert palette[18:20] == ["Wyatt • Ivory", "Wyatt • Warm ivory"]
    mat = E.load_asset(path) if E.does_asset_exist(path) else E.duplicate_asset(parent.get_path_name(), path)
    if "ToothLight" in map(str, L.get_scalar_parameter_names(mat)):
        return mat
    prop = u.MaterialProperty.MP_BASE_COLOR
    color = L.get_material_property_input_node(mat, prop)
    output = L.get_material_property_input_node_output_name(mat, prop)
    uv = L.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, -900, -800)
    light = L.create_material_expression(mat, u.MaterialExpressionScalarParameter, -900, -650)
    light.set_editor_properties({"parameter_name": "ToothLight", "default_value": 1.0})
    mask = L.create_material_expression(mat, u.MaterialExpressionCustom, -580, -800)
    inputs = []
    for name in ("AtlasUV", "EnamelLight"):
        pin = u.CustomInput()
        pin.set_editor_property("input_name", name)
        inputs.append(pin)
    mask.set_editor_properties({
        "inputs": inputs,
        "description": "Wyatt enamel",
        "output_type": u.CustomMaterialOutputType.CMOT_FLOAT1,
        "code": "float2 cell = floor(AtlasUV * 8.0);\n"
                "return (cell.y == 5 && (cell.x == 2 || cell.x == 3)) ? EnamelLight : 1.0;",
    })
    mul = L.create_material_expression(mat, u.MaterialExpressionMultiply, -250, -500)
    assert L.connect_material_expressions(uv, "", mask, "AtlasUV")
    assert L.connect_material_expressions(light, "", mask, "EnamelLight")
    assert L.connect_material_expressions(color, output, mul, "A")
    assert L.connect_material_expressions(mask, "", mul, "B")
    assert L.connect_material_property(mul, "", prop)
    L.recompile_material(mat)
    save(mat)
    return mat


def shade(mesh):
    textures = json.loads((root / "textures.json").read_text())
    parent = parent_material()
    instances = {}
    for region, inputs in textures.items():
        name = "MI_Wyatt_" + region
        path = dst + "/" + name
        mat = (
            E.load_asset(path)
            if E.does_asset_exist(path)
            else A.create_asset(name, dst, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        )
        variant = {"Trim": trim_material, "Face": face_material}.get(region)
        material = variant(parent) if variant else parent
        panel_reveal(material)
        L.set_material_instance_parent(mat, material)
        L.clear_all_material_instance_parameters(mat)
        if region == "Cloth":
            # Preserve the unlined interior of the open shirt and rolled sleeves.
            overrides = mat.get_editor_property("base_property_overrides")
            overrides.set_editor_property("override_two_sided", True)
            overrides.set_editor_property("two_sided", True)
            mat.set_editor_property("base_property_overrides", overrides)
        for key, asset in inputs.items():
            task = u.AssetImportTask()
            task.set_editor_properties(
                {
                    "filename": str(root / (asset + ".png")),
                    "destination_path": dst,
                    "destination_name": asset,
                    "automated": True,
                    "replace_existing": True,
                    "save": False,
                }
            )
            A.import_asset_tasks([task])
            tex = E.load_asset(dst + "/" + asset)
            assert tex, asset
            tex.set_editor_property("lod_group", u.TextureGroup.TEXTUREGROUP_CHARACTER)
            if key != "BaseColor":
                tex.set_editor_property(
                    "compression_settings",
                    u.TextureCompressionSettings.TC_NORMALMAP
                    if key == "Normal"
                    else u.TextureCompressionSettings.TC_GRAYSCALE,
                )
                tex.set_editor_property("srgb", False)
            if region == "Trim":
                tex.set_editor_property("mip_gen_settings", u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            save(tex)
            L.set_material_instance_texture_parameter_value(mat, key, tex)
        # Preserve the encounter's reveal, allowing highlights on copper, glass rims and leather.
        for param, val in {
            "StyleNormalStrength": 0.45,
            "StyleRoughnessWeight": 0.22,
            "StyleSpecular": 0.35,
            "StyleMetallicWeight": 0.78,
            "MetallicScale": float("Metallic" in inputs),
        }.items():
            L.set_material_instance_scalar_parameter_value(mat, param, val)
        L.update_material_instance(mat)
        log(
            "Materials",
            region,
            L.get_material_instance_texture_parameter_value(mat, "BaseColor"),
            L.get_material_instance_scalar_parameter_value(mat, "StyleRoughnessWeight"),
        )
        save(mat)
        instances["Wyatt_" + region] = mat
        log("Built", region)
    bind(mesh, instances)


def bind(mesh, instances):
    # Stay invisible in the reference mesh, portraits and single-node idles.
    # During static the gesture supplies the animated hair material instead.
    name = "MI_Wyatt_Flyaways"
    path = dst + "/" + name
    hidden = (
        E.load_asset(path)
        if E.does_asset_exist(path)
        else A.create_asset(name, dst, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    )
    L.set_material_instance_parent(hidden, instances["Wyatt_Hair"])
    L.set_material_instance_scalar_parameter_value(hidden, "Dissolve", 0.0)
    L.update_material_instance(hidden)
    save(hidden)
    instances["Wyatt_Flyaways"] = hidden
    slots = mesh.get_editor_property("materials")
    for index, slot in enumerate(slots):
        slot.material_interface = instances[str(slot.material_slot_name)]
        slots[index] = slot
    mesh.modify()
    mesh.set_editor_property("materials", slots)
    save(mesh)


if __name__ == "__main__":
    needed = ["Wyatt.fbx", "Wyatt_LOD1.fbx", "Wyatt_LOD2.fbx", "textures.json"]
    for path in needed:
        if not (root / path).is_file():
            raise FileNotFoundError(root / path)
    if not skel:
        raise RuntimeError("Wyatt needs the original FaultyWiring skeleton")
    shade(build())
