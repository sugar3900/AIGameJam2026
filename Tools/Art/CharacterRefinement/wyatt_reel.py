"""Recreate Wyatt's expression action and studio scene from the neutral rig."""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from studio import frame, studio


def animate(scene, wyatt, armature, poses, timing):
    keys = wyatt.data.shape_keys
    controls = [k for k in keys.key_blocks if k.name.startswith(("eye", "brow", "jaw", "mouth"))]
    allowed = {k.name for k in controls} | {"Gaze X", "Gaze Z"}
    missing = {name for pose in poses.values() for name in pose} - allowed
    if missing:
        raise ValueError(f"Missing controls on Wyatt: {sorted(missing)}")
    scene.frame_start, scene.frame_end = 1, 288
    scene.render.fps, scene.render.fps_base = 24, 1
    scene.timeline_markers.clear()
    for cue in timing["expressions"]:
        f, name = cue["frame"], cue["pose"]
        if cue.get("marker"):
            scene.timeline_markers.new(name, frame=f)
        values = {k: v * cue.get("strength", 1) for k, v in poses[name].items()}
        values.update(cue.get("override", {}))
        for k in controls:
            k.value = values.get(k.name, 0)
            group = "Brows" if k.name.startswith("brow") else "Eyes" if k.name.startswith("eye") else "Mouth"
            k.keyframe_insert(data_path="value", frame=f, group=group)

    # Convert character-space head motion to the two bones' local rest axes.
    for f, yaw, pitch, roll in timing["head_frame_yaw_pitch_roll"]:
        for name, weight in [("head", .84), ("neck_02", .16)]:
            bone = armature.pose.bones[name]
            q = bone.bone.matrix_local.to_quaternion()
            turn = Euler(tuple(math.radians(v * weight) for v in (pitch, roll, yaw)))
            bone.rotation_quaternion = q.inverted() @ turn.to_quaternion() @ q
            bone.keyframe_insert(data_path="rotation_quaternion", frame=f, group=name)
    for f, gx, gz in timing["gaze_frame_x_z"]:
        for name, value in [("Gaze X", gx), ("Gaze Z", gz)]:
            wyatt[name] = float(value)
            wyatt.keyframe_insert(data_path=f'["{name}"]', frame=f, group="Gaze")

    for data, title in [(keys, "Face"), (wyatt, "Face and gaze"), (armature, "Head")]:
        action = data.animation_data.action
        action.name = "Wyatt | " + title
        for bag in action.layers[0].strips[0].channelbags:
            for curve in bag.fcurves:
                for p in curve.keyframe_points:
                    p.interpolation = "BEZIER"
                    p.handle_left_type = p.handle_right_type = "AUTO_CLAMPED"
                curve.update()
    scene.frame_set(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    path = opts.output.resolve()
    if path.exists() or path.suffix != ".blend":
        parser.error("Choose a new .blend filename.")
    scene = bpy.context.scene
    wyatt, armature = scene.objects["Wyatt"], scene.objects["Armature"]
    for data in [wyatt.data.shape_keys, wyatt, armature]:
        if data.animation_data and data.animation_data.action:
            parser.error(f"Open the neutral rig first. {data.name} already has an action.")
    poses = (HERE / "wyatt_poses.json").read_text()
    timing = json.loads((HERE / "wyatt_timing.json").read_text())
    camera = studio(scene, 5)
    frame(camera, (0, -4, 162.32), 27.6, 0, 0)
    scene.objects["Glasses"].hide_set(False)
    scene.objects["Glasses"].hide_render = False
    scene.render.resolution_x = scene.render.resolution_y = 960
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = scene.cycles.glossy_bounces = 2
    scene.cycles.use_animated_seed = False
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 97
    scene.render.filepath = "//Frames/"
    animate(scene, wyatt, armature, json.loads(poses), timing)
    bpy.data.texts.new("Wyatt - poses.json").write(poses)
    bpy.ops.object.select_all(action="DESELECT")
    wyatt.select_set(True)
    bpy.context.view_layer.objects.active = wyatt
    wyatt.active_shape_key_index = wyatt.data.shape_keys.key_blocks.find("mouthSmileTeeth")
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 5
            space.shading.color_type = "TEXTURE"
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)


if __name__ == "__main__":
    main()
