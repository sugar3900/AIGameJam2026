"""Shared skeleton and coordinate conversion for Wyatt's dialogue animation."""

import json
from math import radians
from pathlib import Path

import bpy
from mathutils import Euler
from mathutils import Matrix as M
from mathutils import Quaternion as Q
from mathutils import Vector as V

here = Path(__file__).resolve().parent
out = here.parents[2] / "SourceArt/Generated/Wyatt"
src = json.loads((out / "idle.json").read_text())
arm = bpy.data.objects["Armature"]
parent = src["parent"]
flip = M.Diagonal((1, -1, 1, 1))
unit = M.Identity(4)


def pose(raw):
    world = {"None": unit}
    for n, (t, (x, y, z, w), scale) in raw.items():
        world[n] = world[parent[n]] @ flip @ M.LocRotScale(V(t), Q((w, x, y, z)).normalized(), None) @ flip
    return world


ref = pose(src["ref"])
for b in arm.data.bones:
    assert (ref[b.name].translation - b.head_local).length < 0.001, (
        b.name,
        ref[b.name].translation,
        b.head_local,
    )


def basis(axis, side):
    z = V(axis).normalized()
    y = z.cross(V(side)).normalized()
    return M((y.cross(z), y, z)).transposed().to_quaternion()


def turn(x=0, y=0, z=0):
    return Euler(tuple(map(radians, (x, y, z)))).to_quaternion()
