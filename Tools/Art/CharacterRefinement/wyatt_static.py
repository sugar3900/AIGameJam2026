"""Bend the sculpted locks on Wyatt's hair. Rest coordinates in centimetres."""

import heapq

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

# Vertex at the end of each curl, reach along its surface (cm), pivot, and
# rotation about the head axes in degrees. Positive X lifts the back of the head.
LOCKS = [
    # Keep the swept forelock close to the brow. The crown carries the lift.
    (5631, 11, (0.7, -8.6, 172.4), (-6, -14, 2)),
    (4007, 8, (2, -10, 169), (-7, -14, 0)),
    (5860, 6.8, (7, -6, 170), (-8, -18, 0)),
    (5506, 5.5, (4.5, -9, 169), (-5, -12, 0)),
    (5432, 6, (2.3, -4.5, 176), (-14, -21, 0)),
    (65, 6, (-5, -9, 169), (-12, 6, 0)),
    # Crown and part
    (7167, 6.5, (3, 1, 177), (10, -13, 0)),
    (7474, 5.5, (4.7, 1, 176), (-5, -10, 3)),
    (1253, 7, (-5.3, 2.2, 175.5), (-31, -8, 4)),
    (829, 7, (-5.5, -3.7, 173.5), (-16, 19, 0)),
    (2836, 7, (-5, 6, 175), (-12, 13, -5)),
    (2711, 6, (-6, 2, 174), (0, 27, -5)),
    (3396, 7, (-3, 4, 177), (24, -19, 0)),
    # The tips at the temples follow the existing sideways sweep.
    (1391, 6, (-9, 1, 170), (7, 31, 3)),
    (79, 5.5, (-8, -4, 167), (-19, 26, 0)),
    (16, 5, (-8, -0.3, 165), (-4, 24, 0)),
    (348, 5, (-8, -3, 166), (-8, 27, 0)),
    (5881, 6, (8, -3, 172), (4, -25, 0)),
    (8076, 6, (9, 3, 173), (0, -26, 0)),
    (8017, 6.5, (9, 1, 169), (4, -32, 1)),
    # Back
    (7715, 8, (6, 5, 174), (14, -22, 0)),
    (3096, 6, (-6, 6, 175), (26, 12, 0)),
    (3815, 7, (-4, 10, 172), (27, -5, 0)),
    (2935, 6, (-8, 7, 172), (23, 12, 0)),
    (7655, 6, (7, 7, 171), (12, -14, 0)),
    (3519, 6, (-5, 11, 168), (18, 9, 0)),
]


def distances(adj, start, radius):
    # Adjacent locks touch in space but have different roots on the surface.
    dist = np.full(len(adj), np.inf)
    dist[start] = 0
    queue = [(0, start)]
    while queue:
        d, i = heapq.heappop(queue)
        if d > dist[i]:
            continue
        for j, length in adj[i]:
            if d + length < min(radius, dist[j]):
                dist[j] = d + length
                heapq.heappush(queue, (d + length, j))
    return dist


def bind_curls(hair, arm):
    """Build a two-bone chain for each lock in the editable Blender rig."""
    mesh = hair.data
    hair.modifiers["Armature"].use_deform_preserve_volume = True
    assert len(mesh.vertices) == 9436, "Recheck curl anchors for changed topology"
    rest = np.array([v.co for v in mesh.vertices])
    edges = np.array([e.vertices[:] for e in mesh.edges])
    a, b = edges.T
    lengths = np.linalg.norm(rest[a] - rest[b], axis=1)
    adj = [[] for _ in rest]
    for (i, j), length in zip(edges, lengths):
        adj[i].append((j, length))
        adj[j].append((i, length))

    # Blend neighbouring rings of the same lock. Smooth on the surface so the
    # back of a wave does not follow the strand just in front of it.
    weights = np.zeros((len(rest), 2 * len(LOCKS)))
    for k, (tip, radius, pivot, angles) in enumerate(LOCKS):
        radius *= 1.16
        d = distances(adj, tip, radius)
        t = np.clip((1 - d / radius) / 0.86, 0, 1)
        w = t * t * (3 - 2 * t)
        t = np.clip((0.54 - d / radius) / 0.36, 0, 1)
        child = t * t * (3 - 2 * t)
        weights[:, 2 * k] = w * (1 - child)
        weights[:, 2 * k + 1] = w * child
    src, dst = np.r_[a, b], np.r_[b, a]
    inv = 1 / np.maximum(0.08, np.r_[lengths, lengths])
    norm = np.bincount(src, inv)[:, None]

    for _ in range(10):
        neighbour = np.zeros_like(weights)
        np.add.at(neighbour, src, inv[:, None] * weights[dst])
        weights = 0.55 * weights + 0.45 * neighbour / norm
    weights[weights < 0.0001] = 0
    weights /= np.maximum(1, weights.sum(axis=1, keepdims=True))

    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    edits = arm.data.edit_bones
    collection = arm.data.collections.new("Static curls")
    rotations = {}
    for tip, radius, pivot, angles in LOCKS:
        start = Vector(pivot)
        end = mesh.vertices[tip].co.copy()
        joint = start.lerp(end, 0.54)
        root = edits.new(f"curl_{tip}")
        root.parent = edits["head"]
        root.head, root.tail = start, joint
        child = edits.new(f"curl_{tip}_tip")
        child.parent = root
        child.head, child.tail = joint, end
        child.use_connect = True
        for bone, amount in [(root, 0.60), (child, 0.52)]:
            collection.assign(bone)
            rotations[bone.name] = Euler(np.radians(angles) * amount).to_quaternion()
    bpy.ops.object.mode_set(mode="OBJECT")
    for k, name in enumerate(rotations):
        group = hair.vertex_groups.new(name=name)
        for i in np.flatnonzero(weights[:, k]):
            group.add([int(i)], weights[i, k], "REPLACE")
        q = arm.data.bones[name].matrix_local.to_quaternion()
        rotations[name] = q.inverted() @ rotations[name] @ q
    head = hair.vertex_groups["head"]
    for i in np.flatnonzero(weights.sum(axis=1) > 0):
        head.add([int(i)], max(0.0, 1.0 - weights[i].sum()), "REPLACE")
    return rotations


def pose_curls(arm, rotations, lift, frizz, frame=None):
    for name, q in rotations.items():
        bone = arm.pose.bones[name]
        bone.rotation_mode = "QUATERNION"
        weight = frizz if name.endswith("_tip") else lift
        bone.rotation_quaternion = Quaternion().slerp(q, weight)
        if frame is not None:
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=name)


def lift_curls(hair):
    """Sample the curl rig on a copy. Export only the existing shared skeleton."""
    arm = hair.parent.copy()
    arm.data = hair.parent.data.copy()
    arm.animation_data_clear()
    arm.data.pose_position = "POSE"
    ob = hair.copy()
    ob.data = hair.data.copy()
    scene = bpy.context.scene
    scene.collection.objects.link(arm)
    scene.collection.objects.link(ob)
    ob.parent = arm
    ob.modifiers["Armature"].object = arm
    ob.shape_key_clear()
    for bone in arm.pose.bones:
        bone.matrix_basis.identity()
    rotations = bind_curls(ob, arm)

    def sample(lift, frizz):
        pose_curls(arm, rotations, lift, frizz)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        return np.array([v.co for v in ob.evaluated_get(deps).data.vertices])

    rest = sample(0, 0)
    basis = np.array([p.co for p in hair.data.vertices])
    assert np.max(abs(basis - rest)) < 0.001
    # Sample the midpoint of each arc and the combined end pose. The cross
    # term rotates a bent tip with its parent. See ApplyCurlPose in Unreal.
    root = sample(1, 0) - rest
    tip = sample(0, 1) - rest
    cross = sample(1, 1) - rest - root - tip
    # L*T = L + T - (L + T - L*T). Use the same basis as the strands so
    # the coupling shape expands their radius when evaluated on its own.
    shapes = {
        "StaticLift": root + cross,
        "StaticFrizz": tip + cross,
        "StaticRootArc": sample(0.5, 0) - rest - 0.5 * root,
        "StaticTipArc": sample(0, 0.5) - rest - 0.5 * tip,
        "StaticCoupling": -cross,
    }
    for name, delta in shapes.items():
        key = hair.shape_key_add(name=name, from_mix=False)
        delta[np.linalg.norm(delta, axis=1) < 0.0001] = 0
        key.data.foreach_set("co", (basis + delta).astype("f").ravel())
    for item in [ob, arm]:
        bpy.data.objects.remove(item, do_unlink=True)
