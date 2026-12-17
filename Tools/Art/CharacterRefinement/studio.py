"""Render registered views of any region in a Z-up Blender scene, looking from -Y.
Use in a fresh background process. Changes stay in memory. See Character refinement.md.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ANGLES = {
    "Front": (0, 0),
    "01-Left-45": (45, 0),
    "02-Right-45": (-45, 0),
    "03-Left-90": (90, 0),
    "04-Right-90": (-90, 0),
    "05-High": (0, 24),
    "06-Low": (0, -21),
}


def look_at(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()


def studio(scene, samples):
    """Recreate the lights used on Wyatt. Sun directions are independent of the target."""
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.use_border = False
    scene.render.film_transparent = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (.65, .63, .61)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    camera = bpy.data.objects.new("Review", bpy.data.cameras.new("Review"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    for pos, energy in [((-100, -130, 245), 2.1), ((100, 90, 215), 3), ((65, -150, 178), 1.04)]:
        data = bpy.data.lights.new("Studio", "SUN")
        lamp = bpy.data.objects.new("Studio", data)
        scene.collection.objects.link(lamp)
        lamp.location = pos
        data.energy = energy
        data.angle = .4
        look_at(lamp, Vector((0, 0, 160)))
    return camera


def frame(camera, center, span, yaw, pitch):
    a, e = math.radians(yaw), math.radians(pitch)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    camera.location = Vector(center) + 300 * direction
    camera.data.ortho_scale = span
    look_at(camera, Vector(center))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--center", nargs=3, type=float, required=True)
    parser.add_argument("--span", type=float, required=True)
    parser.add_argument("--height", type=int, default=1400)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--hide", action="append", default=[])
    parser.add_argument("--clay", action="store_true")
    parser.add_argument("--views", choices=ANGLES, nargs="+", default=list(ANGLES))
    opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if opts.span <= 0 or opts.height < 20 or opts.height % 5 or opts.samples < 1:
        parser.error("Use a positive span and sample count, and height divisible by five (minimum 20).")
    scene = bpy.context.scene
    for name in opts.hide:
        scene.objects[name].hide_render = True
    if opts.clay:
        clay = bpy.data.materials.new("Study clay")
        clay.use_nodes = True
        bsdf = clay.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (.46, .42, .39, 1)
        bpy.context.view_layer.material_override = clay
    camera = studio(scene, opts.samples)
    scene.render.resolution_x = opts.height * 4 // 5
    scene.render.resolution_y = opts.height
    scene.render.image_settings.file_format = "PNG"
    opts.output.mkdir(parents=True, exist_ok=False)
    report = {
        "source": Path(bpy.data.filepath).name, "blender": bpy.app.version_string,
        "frame": scene.frame_current, "metres_per_unit": scene.unit_settings.scale_length,
        "center": opts.center, "vertical_span": opts.span, "height": opts.height,
        "samples": opts.samples, "clay": opts.clay, "views": {},
        "hidden": [o.name for o in scene.objects if o.hide_render],
        "meshes": {o.name: {"vertices": len(o.data.vertices), "polygons": len(o.data.polygons),
                            "uv": o.data.uv_layers.keys(),
                            "keys": o.data.shape_keys.key_blocks.keys() if o.data.shape_keys else []}
                   for o in scene.objects if o.type == "MESH"},
    }
    for name in opts.views:
        yaw, pitch = ANGLES[name]
        frame(camera, opts.center, opts.span, yaw, pitch)
        bpy.context.view_layer.update()
        report["views"][name] = {"yaw": yaw, "pitch": pitch, "matrix_world": list(map(list, camera.matrix_world))}
        scene.render.filepath = str(opts.output.resolve() / (name + ".png"))
        bpy.ops.render.render(write_still=True)
    (opts.output / "capture.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
