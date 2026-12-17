"""Wyatt's tapered secondary curls pivot about vertices of the moving sculpt, in centimetres."""

from math import cos, pi, radians, sin

import bpy
import numpy as np
from mathutils import Quaternion, Vector
from wyatt_static import LOCKS, distances

# Bases of the locks in wyatt_static.LOCKS, in order (except the small
# overlapping lock 5506). Root vertex, radius, turn about Y, share of early
# lift, and rest guides relative to the root. Each guide is one rigid curve.
GUIDES = [
    (
        1136,
        0.37,
        -12,
        0.37,
        [
            (0.64, -1.07, 0.025),
            (1.79, -1.73, -0.34),
            (3.37, -2.18, -1.18),
            (5.46, -2.35, -2.01),
            (7.14, -2.33, -2.07),
            (8.47, -2.02, -1.29),
            (8.96, -1.64, -0.08),
            (8.76, -1.44, 0.83),
        ],
    ),
    (
        4003,
        0.195,
        -11,
        0.56,
        [
            (1.056, -0.994, -0.572),
            (2.438, -1.619, -1.214),
            (4.101, -1.734, -1.276),
            (5.245, -1.637, -0.572),
            (5.694, -1.338, 0.326),
        ],
    ),
    (
        5543,
        0.355,
        -13,
        0.28,
        [
            (1.043, -0.762, 0.025),
            (2.12, -1.184, 0.058),
            (3.155, -1.416, 0.422),
            (4.016, -1.408, 0.944),
            (4.753, -1.267, 1.143),
            (5.44, -1.027, 0.853),
        ],
    ),
    (
        5322,
        0.31,
        -15,
        0.48,
        [
            (0.83, -0.796, 0.813),
            (2.067, -1.029, 1.41),
            (3.062, -1.055, 2.31),
            (3.373, -0.977, 3.192),
            (3.131, -0.9, 4.057),
        ],
    ),
    (
        970,
        0.14,
        14,
        0.31,
        [
            (-0.511, -0.849, 0.135),
            (-0.781, -1.607, 0.736),
            (-1.044, -2.418, 1.78),
            (-0.871, -2.936, 2.426),
            (-0.398, -3.222, 2.764),
        ],
    ),
    (
        7066,
        0.19,
        -28,
        0.24,
        [
            (0.576, 0.201, 0.838),
            (1.434, 0.69, 1.802),
            (2.466, 1.132, 1.789),
            (3.337, 1.273, 1.28),
            (3.678, 1.474, 0.71),
        ],
    ),
    (
        7090,
        0.305,
        -11,
        0.46,
        [
            (0.956, -0.692, 0.792),
            (2.093, -1.01, 1.101),
            (3.403, -1.147, 0.937),
            (4.696, -1.101, 0.255),
            (5.314, -0.91, 0.082),
            (5.697, -0.773, 0.255),
        ],
    ),
    (
        2806,
        0.555,
        -15,
        0.36,
        [
            (-0.797, -0.604, 1.086),
            (-0.587, -1.612, 2.593),
            (0.342, -2.532, 3.872),
            (1.612, -3.084, 4.783),
            (1.918, -3.364, 5.747),
            (1.358, -3.434, 6.658),
        ],
    ),
    (
        901,
        0.415,
        19,
        0.49,
        [
            (-1.001, -0.628, 0.519),
            (-1.966, -1.165, 1.993),
            (-2.102, -1.447, 3.494),
            (-1.811, -1.565, 4.559),
            (-1.92, -1.583, 5.232),
            (-2.666, -1.538, 5.824),
        ],
    ),
    (
        3167,
        0.13,
        14,
        0.21,
        [
            (-0.722, -0.216, 0.479),
            (-1.067, -0.817, 1.465),
            (-0.979, -1.107, 2.417),
            (-0.722, -1.181, 3.193),
            (-0.945, -1.249, 3.8),
        ],
    ),
    (
        3154,
        0.18,
        22,
        0.39,
        [
            (-0.929, -0.13, 0.878),
            (-1.865, -0.245, 1.008),
            (-2.585, -0.439, 0.806),
            (-3.312, -0.454, 0.245),
            (-3.586, -0.367, -0.158),
        ],
    ),
    (
        3196,
        0.265,
        -17,
        0.39,
        [
            (0.402, 0.705, 1.025),
            (1.214, 1.73, 1.697),
            (2.427, 2.558, 1.894),
            (3.526, 3.214, 2.025),
            (4.166, 3.551, 2.534),
            (4.239, 3.715, 3.313),
        ],
    ),
    (
        2661,
        0.342,
        24,
        0.3,
        [
            (-0.861, -0.46, 0.161),
            (-1.745, -0.752, 0.737),
            (-2.657, -0.912, 0.781),
            (-3.446, -0.934, 0.496),
            (-3.935, -0.825, 0.606),
        ],
    ),
    (
        414,
        0.136,
        19,
        0.52,
        [
            (-0.61, -1.056, 0.337),
            (-1.693, -2.111, 0.346),
            (-2.812, -3.012, 0.846),
            (-3.494, -3.458, 1.765),
            (-3.422, -3.713, 2.257),
        ],
    ),
    (
        613,
        0.165,
        16,
        0.26,
        [
            (-0.782, 0.238, -0.586),
            (-2.057, 0.145, -1.097),
            (-3.23, 0.085, -1.062),
            (-4.156, 0.009, -0.484),
            (-4.556, -0.255, 0.212),
        ],
    ),
    (
        411,
        0.157,
        18,
        0.52,
        [
            (-1.114, -0.853, -0.379),
            (-2.062, -1.288, -0.561),
            (-2.876, -1.572, -0.403),
            (-3.508, -1.667, 0.15),
        ],
    ),
    (
        5694,
        0.398,
        -14,
        0.54,
        [
            (0.794, -0.527, -0.141),
            (1.81, -0.883, -0.089),
            (2.775, -1.054, 0.43),
            (3.695, -0.994, 1.209),
            (4.445, -0.883, 1.388),
            (4.957, -0.742, 1.165),
        ],
    ),
    (
        7425,
        0.152,
        -18,
        0.23,
        [
            (1.035, 0.957, 0.496),
            (2.523, 1.601, 0.931),
            (3.724, 1.392, 0.426),
            (4.359, 1.018, -0.505),
            (4.829, 0.757, -0.783),
        ],
    ),
    (
        7359,
        0.327,
        -16,
        0.42,
        [
            (0.988, -0.58, -0.24),
            (2.18, -0.94, -0.39),
            (3.168, -0.561, -0.261),
            (4.108, -0.363, 0.585),
            (4.606, -0.111, 0.956),
            (5.167, 0.103, 0.972),
        ],
    ),
    (
        7534,
        0.22,
        -19,
        0.49,
        [
            (0.907, 0.559, 0.332),
            (1.993, 1.021, 1.304),
            (2.973, 1.312, 2.074),
            (4.034, 1.426, 2.341),
            (4.69, 1.482, 2.066),
        ],
    ),
    (
        2980,
        0.161,
        18,
        0.52,
        [
            (-0.968, 0.624, 0.248),
            (-1.984, 1.832, 1.224),
            (-2.112, 2.552, 2.12),
            (-1.872, 3.072, 2.864),
            (-1.192, 3.448, 3.232),
        ],
    ),
    (
        3259,
        0.29,
        -15,
        0.32,
        [
            (0.379, 1.106, 0.577),
            (1.003, 2.038, 1.509),
            (2.046, 2.757, 2.283),
            (2.86, 3.247, 2.315),
            (3.508, 3.563, 2.062),
        ],
    ),
    (
        2983,
        0.15,
        16,
        0.26,
        [
            (-1.175, 0.765, 0.294),
            (-2.1, 1.905, 0.338),
            (-2.75, 3.008, -0.062),
            (-3.275, 3.257, -0.979),
            (-3.774, 3.302, -1.104),
        ],
    ),
    (
        7511,
        0.27,
        -14,
        0.41,
        [
            (0.856, 0.728, -0.152),
            (1.944, 1.464, 0.088),
            (2.912, 2.032, 0.736),
            (3.504, 2.376, 1.6),
            (3.528, 2.52, 2.352),
        ],
    ),
    (
        3493,
        0.166,
        12,
        0.51,
        [
            (-0.574, 1.115, 0.5),
            (-0.976, 2.116, 0.262),
            (-1.263, 3.157, -0.5),
            (-1.812, 3.518, -1.173),
            (-2.189, 3.567, -1.099),
        ],
    ),
]
RESOLUTION = ((24, 6), (16, 5), (11, 4))
CHANNELS = ("StaticLift", "StaticFrizz", "StaticRootArc", "StaticTipArc", "StaticCoupling")


def curve(path, count):
    points = [Vector((0, 0, 0)), *map(Vector, path)]
    for j in range(count + 1):
        u = j * len(path) / count
        k = min(int(u), len(path) - 1)
        u -= k
        a, b, c, d = (points[min(len(path), max(0, k + i))] for i in (-1, 0, 1, 2))
        yield b + 0.5 * u * ((c - a) + u * ((2 * a - 5 * b + 4 * c - d) + u * (-a + 3 * b - 3 * c + d)))


# Quadratic paths in the 4096px Portrait atlas, in image coordinates. Trace
# the rest guide on its parent, then stay on one continuous island through
# overlaps and UV seams. Keys are the attachment vertices, shared by all LODs.
GRAIN = {
    1136: ((564, 3919), (986, 3776), (1099, 4007)),
    4003: ((1026, 3490), (1284, 3501), (1388, 3642)),
    5543: ((1871, 1860), (1796, 1827), (1743, 1774)),
    5322: ((158, 2408), (197, 2364), (204, 2325)),
    970: ((625, 2700), (615, 2751), (558, 2771)),
    7066: ((3491, 1166), (3533, 1146), (3560, 1132)),
    7090: ((3555, 992), (3580, 976), (3606, 941)),
    2806: ((3131, 1613), (3085, 1627), (3020, 1619)),
    901: ((2442, 2190), (2494, 2171), (2540, 2176)),
    3167: ((3457, 3262), (3451, 3281), (3452, 3296)),
    3154: ((3176, 451), (3229, 505), (3201, 545)),
    3196: ((1092, 258), (1171, 257), (1234, 224)),
    2661: ((3501, 2601), (3526, 2588), (3539, 2607)),
    414: ((2847, 1269), (2730, 1250), (2613, 1262)),
    613: ((1910, 87), (1934, 84), (1956, 68)),
    411: ((3952, 1156), (3963, 1171), (3971, 1188)),
    5694: ((3026, 4001), (2977, 3977), (2920, 3967)),
    7425: ((577, 113), (613, 113), (633, 107)),
    7359: ((1651, 2593), (1599, 2570), (1595, 2505)),
    7534: ((3801, 3007), (3815, 2933), (3852, 2872)),
    2980: ((2796, 876), (2837, 859), (2857, 782)),
    3259: ((4013, 3534), (3999, 3481), (3974, 3442)),
    2983: ((4024, 2486), (4010, 2525), (3995, 2529)),
    7511: ((312, 1822), (356, 1764), (406, 1722)),
    3493: ((2819, 1858), (2817, 1894), (2771, 1883)),
}


def sweep(path, width, steps, sides, grain):
    a, b, c = map(Vector, grain)
    half_width = min(64 * width, (c - a).length * 0.13)
    spine = list(curve(path, steps))
    normal = Vector((0, -1, 0))
    for j, p in enumerate(spine):
        t = j / steps
        tangent = (spine[min(steps, j + 1)] - spine[max(0, j - 1)]).normalized()
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        side = tangent.cross(normal)
        # A narrow attachment, a broad shoulder, and a long pointed tip.
        r = width * (0.13 + 0.94 * sin(min(1, t * 2.7) * pi / 2) ** 1.4) * (1 - 0.955 * t**2.3)
        roll = 0.65 * (t - 0.4)
        wide = side * cos(roll) + normal * sin(roll)
        thin = normal * cos(roll) - side * sin(roll)
        center = a.lerp(b, t).lerp(b.lerp(c, t), t)
        across = (b - a).lerp(c - b, t).orthogonal().normalized() * half_width
        for i in range(sides):
            angle = 2 * pi * i / sides
            u, v = center + across * sin(angle + 0.24)
            point = p + r * (thin * (0.68 * cos(angle)) + wide * sin(angle))
            yield point, (u / 4096, 1 - v / 4096)


def shade_locks(mesh, scalp, sides, ranges):
    """Transfer light response along each lock without sampling its neighbours."""
    rest = np.array([v.co for v in scalp.vertices])
    surface = np.array([v.normal for v in scalp.vertices])
    adj = [[] for _ in rest]
    for edge in scalp.edges:
        i, j = edge.vertices
        length = np.linalg.norm(rest[i] - rest[j])
        adj[i].append((j, length))
        adj[j].append((i, length))

    normals = []
    tips = [tip for tip, *_ in LOCKS if tip != 5506]
    for (root, *_), tip, span in zip(GUIDES, tips, ranges, strict=True):
        # Keep a corridor around the shortest surface path from root to tip.
        to_tip = distances(adj, tip, np.inf)
        via = distances(adj, root, np.inf) + to_tip
        ids = np.flatnonzero(via < to_tip[root] + 1.5)
        for start in range(span.start, span.stop, sides):
            ring = mesh.vertices[start : start + sides]
            center = np.mean([v.co for v in ring], axis=0)
            d2 = np.sum((rest[ids] - center) ** 2, axis=1)
            weights = np.exp((d2.min() - d2) / 0.72)
            direction = Vector(weights @ surface[ids]).normalized()
            for v in ring:
                normals.append(tuple(v.normal.lerp(direction, 0.85).normalized()))
    mesh.normals_split_custom_set_from_vertices(normals)


def make_wisps(hair, level=0):
    steps, sides = RESOLUTION[level]
    vertices, uvs, faces = [], [], []
    ranges = []
    for index, width, angle, lead, path in GUIDES:
        root = hair.data.vertices[index].co
        start = len(vertices)
        for point, uv in sweep(path, width, steps, sides, GRAIN[index]):
            vertices.append(root + point)
            uvs.append(uv)
        for j in range(steps):
            ring = start + j * sides
            for i in range(sides):
                a = ring + i
                b = ring + (i + 1) % sides
                faces.append((a, b, b + sides, a + sides))
        faces.append(tuple(reversed(range(start, start + sides))))
        faces.append(tuple(range(start + steps * sides, len(vertices))))
        ranges.append(slice(start, len(vertices)))
    mesh = bpy.data.meshes.new("Tapered copper curls")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(hair.data.materials[0])
    for poly in mesh.polygons:
        poly.use_smooth = True
    layer = mesh.uv_layers.new(name="Portrait")
    for loop in mesh.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    shade_locks(mesh, hair.data, sides, ranges)
    ob = bpy.data.objects.new("Wyatt • Flyaways", mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = hair.parent
    ob.modifiers.new("Armature", "ARMATURE").object = hair.parent
    return ob, ranges


def radial_offsets(ob, level):
    # Taper visibility by radius alone. The full curve stays on its pivot,
    # even during the last few frames before the material switches off.
    sides = RESOLUTION[level][1]
    rings = np.array([v.co for v in ob.data.vertices], dtype=float).reshape(-1, sides, 3)
    return (rings - rings.mean(axis=1, keepdims=True)).reshape(-1, 3) * 0.91


def turn_delta(local, radial, angle, u):
    rotation = Quaternion((0, 1, 0), radians(angle) * u)
    return (local + radial * u * (2 - u)) @ np.array(rotation.to_matrix()).T - local


def bake_wisps(hair, level=0):
    ob, ranges = make_wisps(hair, level)
    ob.vertex_groups.new(name="head").add(list(range(len(ob.data.vertices))), 1, "REPLACE")
    radial = radial_offsets(ob, level)
    basis = np.array([v.co for v in ob.data.vertices]) - radial
    ob.data.vertices.foreach_set("co", basis.astype("f").ravel())
    ob.shape_key_add(name="Basis", from_mix=False)
    keys = hair.data.shape_keys.key_blocks
    changes = {key.name: np.zeros_like(basis) for key in list(keys)[1:]}
    for span, (index, _, angle, lead, _) in zip(ranges, GUIDES):
        root = np.array(hair.data.vertices[index].co)
        # Every existing hair control, including idle sway, moves the pivot.
        for name, delta in changes.items():
            delta[span] = np.array(keys[name].data[index].co) - root

        # Expand u*full + 4*u*(1-u)*arc at u=a*lift+b*frizz in the
        # five existing morph weights. Only the curve rotates about its pivot.
        local = basis[span] - root
        full = turn_delta(local, radial[span], angle, 1)
        arc = turn_delta(local, radial[span], angle, 0.5) - full / 2
        a, b = lead, 1 - lead
        coupling = 4 * a * b * arc
        # Using L*T directly would put -2*coupling into one isolated key.
        # That turns the thin rest rings inside out and reverses FBX morph
        # normals. Expand the same polynomial in L, T and L + T - L*T.
        deltas = [a * full - coupling, b * full - coupling, a * a * arc, b * b * arc, 2 * coupling]
        for name, delta in zip(CHANNELS, deltas):
            changes[name][span] += delta
    for name, delta in changes.items():
        key = ob.shape_key_add(name=name, from_mix=False)
        key.value = 0
        key.data.foreach_set("co", (basis + delta).astype("f").ravel())
    return ob


def animate_wisps(hair, arm, motion):
    """Key one rigid bone per strand, following the evaluated curl surface."""
    ob, ranges = make_wisps(hair)
    radial = radial_offsets(ob, 0)
    ob.shape_key_add(name="Basis")
    fade = ob.shape_key_add(name="Fade strands", from_mix=False)
    thin = np.array([v.co for v in ob.data.vertices]) - radial
    fade.data.foreach_set("co", thin.astype("f").ravel())
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    edits = arm.data.edit_bones
    collection = arm.data.collections.new("Flyaways")
    for index, _, _, _, path in GUIDES:
        bone = edits.new(f"wisp_{index}")
        bone.parent = edits["head"]
        bone.head = hair.data.vertices[index].co
        bone.tail = bone.head + Vector(path[-1])
        collection.assign(bone)
    bpy.ops.object.mode_set(mode="OBJECT")
    for span, (index, *_) in zip(ranges, GUIDES):
        group = ob.vertex_groups.new(name=f"wisp_{index}")
        group.add(list(range(span.start, span.stop)), 1, "REPLACE")

    for f, (lift, tips) in enumerate(motion):
        bpy.context.scene.frame_set(f)
        ob.hide_viewport = ob.hide_render = max(lift, tips) <= 0.01
        for prop in ("hide_render", "hide_viewport"):
            ob.keyframe_insert(data_path=prop, frame=f)
        fade.value = (1 - (lift + tips) * 0.5) ** 2
        fade.keyframe_insert(data_path="value", frame=f)
        deps = bpy.context.evaluated_depsgraph_get()
        vertices = hair.evaluated_get(deps).data.vertices
        head = arm.pose.bones["head"]
        back = head.bone.matrix_local @ head.matrix.inverted()
        anchors = [back @ vertices[g[0]].co for g in GUIDES]
        for anchor, (index, _, angle, lead, _) in zip(anchors, GUIDES):
            bone = arm.pose.bones[f"wisp_{index}"]
            q = bone.bone.matrix_local.to_quaternion()
            bone.location = q.inverted() @ (anchor - bone.bone.head_local)
            turn = Quaternion((0, 1, 0), radians(angle) * (lead * lift + (1 - lead) * tips))
            bone.rotation_mode = "QUATERNION"
            bone.rotation_quaternion = q.inverted() @ turn @ q
            for channel in ("location", "rotation_quaternion"):
                bone.keyframe_insert(data_path=channel, frame=f, group=bone.name)


def check_attachments(hair, wisps, level):
    """Check the pivots and the per-key normals written by the FBX exporter."""
    _, sides = RESOLUTION[level]
    keys = hair.data.shape_keys.key_blocks
    # Lower detail levels renumber the original vertices.
    rest = np.array([v.co for v in hair.data.vertices])
    strands = wisps.data.shape_keys.key_blocks
    rest_normals = np.array(strands[0].normals_vertex_get()).reshape(-1, 3)
    for key in strands:
        if key.name in CHANNELS:
            normals = np.array(key.normals_vertex_get()).reshape(-1, 3)
            alignment = (normals * rest_normals).sum(axis=1)
            assert alignment.min() > 0, (level, key.name, "Reversed strand normal", alignment.argmin())
        points = np.array([v.co for v in key.data]).reshape(len(GUIDES), -1, 3)
        centers = points[:, :sides].mean(axis=1)
        if key == strands[0]:
            indices = [np.linalg.norm(rest - center, axis=1).argmin() for center in centers]
        expected = np.array([keys[key.name].data[i].co for i in indices])
        error = np.linalg.norm(centers - expected, axis=1)
        assert error.max() < 0.0001, (level, key.name, GUIDES[error.argmax()][0], error.max())
