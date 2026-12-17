"""Wyatt's full-body sequences. Run in Blender with the studio Wyatt.blend open.

All keys use film frames at 30 fps and Blender component space (cm). The root
stays at the encounter mark. Pelvis travel is baked into the animation, never
applied to the pawn or the camera. --check tests skinned hands against the coat.
--action writes an editable copy, leaving the studio rig and its idle intact.
"""

import json
import sys
from bisect import bisect_right
from math import sqrt
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wyatt_acting import BASE, IDLE, apply_pose, solve
from wyatt_body_poses import POSES, REST, RESTS, Hand, Low, Pose, heart
from wyatt_rig import M, Q, V, arm, basis, flip, out, parent, src, turn

# Hand targets use the same right-side convention for either arm as dialogue.
# The free hand lags the landing, then opens again on the recovery.
arrive = {
    0: Pose(
        (28, -21, -32),
        (34, -18, -24),
        (15, 17, 8, 8),
        Hand((-28, -31, 123), (0.1, -1, 0.3), (0.8, 0, -0.6), "loose"),
        Hand((-23, -29, 134), (0.55, -0.75, 0.4), (0.5, 0, -0.8), "shape"),
    ),
    8: Pose(
        (7, -17, -28),
        (15, -14, -16),
        (11, 10, 18, 2),
        Hand((-38, -29, 121), (-0.5, -0.84, -0.07), (0.3, -0.5, -0.7), "reach"),
        Hand((-47, -16, 152), (-1, -0.6, 0.8), (0, -0.92, -0.4), "stop"),
    ),
    14: Pose(
        (-6, 5, -15),
        (11, 1, -11),
        (11, 2, 13, -4),
        Hand((-49, -21, 133), (-0.9, -0.7, 0.6), (0.2, -0.8, -0.6), "stop"),
        # Sweep the left arm behind his shoulder, clear of the television.
        Hand((-53, 3, 140), (-1, -0.53, -0.08), (0.13, -0.45, -1), "steady", (-9, 11, -23)),
    ),
    20: Pose(
        (7, 10, 4),
        (15, 9, -9),
        (8, 5, 1, 7),
        Hand((-53, -26, 125), (-0.6, -1, -0.32), (0.9, -0.35, -0.38), "steady"),
        Hand((-34, 3, 107), (-0.51, -0.22, -1), (0.83, -0.26, -0.32), "reach", (1, 20, -18)),
    ),
    26: Pose(
        (27, 6, 12),
        (35, 11, 1),
        (10, 14, 6, 10),
        Hand((-32, -41, 103), (0.04, -0.35, -1), (0.74, -0.6, -0.13), "reach"),
        Low(-6, 6, 11),
        (8, -5, 0),
    ),
    31: Pose((19, 1, 13), (30, 4, -2), (4, 10, 10, 7), Low(21, 15, 20), Low(11, 10, 14)),
    39: Pose((5, -5, 7), (-3, -6, -2), (-6, 6, 3, -4), Low(6, 8, 14), Low(2, 15, 6)),
    46: Pose((-3, -6, 1), (-7, -7, 3), (1, 1, 7, -3), Low(-1, 6, 7), Low(-3, 5, 1)),
    54: Pose((1, -2, -2), (1, -2, 1), (-2, 3, 1, 1), Low(5, 2, 9), Low(4, 2, 6)),
    63: None,
}

# Pelvis offset and yaw, right and left ankle offsets, then shoe angles.
# Landing is toe-first. Keep the lead boot planted while the trailing leg
# absorbs the fall. Give the torso an extra two frames to fold at the waist.
still = (0, 0, 0)
home = (*still, 0, *still, *still, *still, *still)
landing = {
    # Both boots swing out ahead of his hips over the plant stand.
    0: (-9, 63, 16, 46, -18, 6, 54, 8, 52, 56, 25, -8, 34, 32, 5, 37),
    7: (-3, 37, 20, 34, -12, 10, 47, 7, 28, 32, 30, 2, 25, 17, 6, 18),
    14: (0, 10, 9, 15, -5, 10, 25, 2, 5, 14, 27, 4, 12, 16, 0, 1),
    18: (-1, 2, -1, 0, -3, 8, 11, 0, 0, 2.56, 20, 8, 0, 8, 0, 0),
    21: (-1, -4, -11, -4, 0, 0, 2, *still, 8, 4, 0, *still),
    24: (-1, -7, -16, -6, *still, *still, *still, *still),
    30: (2, -4, -9, -7, *still, *still, *still, *still),
    39: (-2, 1, -1, -3, *still, *still, *still, *still),
    45: (-1, 1, 0.3, 0, *still, *still, *still, *still),
    52: (0, 0, -0.5, 0, *still, *still, *still, *still),
    63: home,
}

# His goodbye starts as a little wave. His eyes lead the turn toward the
# panel and the elbow drops just before he pushes back off the front boot.
# Turn the hips in the air and tuck the wrist inside the open door's edge.
# Carry both ankles around the same arc to keep the knees apart.
wave = Pose(
    (2, -4, 9),
    (-3, 6, -6),
    (11, 7, -6, -3),
    Hand((-30, -32, 145), (-0.31, -0.2, 1), (0.25, -1, 0.03), "steady", (-18, 2, -24)),
    Low(3, 4, 10),
)
depart = {
    0: None,
    8: Pose(
        (3, 1, 6),
        (5, -3, 1),
        (4, 11, -3, 1),
        Hand((-29, -24, 113), (0, -1, 0.56), (0.89, -0.17, -0.43), "loose"),
        Low(1, 1, 8),
    ),
    16: wave,
    22: wave._replace(
        chest=(-1, -3, 4),
        head=(-1, 3, -1),
        right=wave.right._replace(wrist=(-23, -31, 145), aim=(0.42, -0.2, 1), shape="stop"),
    ),
    28: wave._replace(
        chest=(1, 2, -6),
        head=(1, -1, -27),
        right=wave.right._replace(wrist=(-33, -30, 141), aim=(-0.46, -0.3, 1)),
    ),
    36: Pose(
        (9, 4, -20),
        (-4, 4, -52),
        (8, 2, 1, 7),
        Hand((-35, -17, 118), (-0.46, -0.83, -0.45), (0.75, -0.6, 0.2), "loose"),
        Low(8, 9, 17),
    ),
    42: Pose(
        (17, -3, -22),
        (4, 3, -38),
        (1, -6, 6, 11),
        Low(2, 21, 6),
        Hand((-24, -37, 108), (0.2, -1, -0.43), (1, 0.13, 0.1), "loose"),
    ),
    49: Pose(
        (-8, -6, -19),
        (-12, -4, -34),
        (13, 12, -8, -8),
        Hand((-24, -27, 140), (-0.17, -0.49, 0.95), (1, 0, -0.25), "loose"),
        Low(-16, 25, 1),
    ),
    56: Pose(
        (-4, 8, -17),
        (-7, -6, -20),
        (11, 16, -4, 2),
        Hand((-23, -33, 150), (-0.4, -0.56, 0.84), (0.89, -0.22, -0.11), "loose"),
        Hand((-38, -22, 105), (-0.15, -0.5, -0.75), (0.9, -0.17, 0.05), "reach"),
    ),
    63: Pose(
        (11, 5, -13),
        (14, -3, -11),
        (8, 12, 11, 7),
        Hand((-24, -27, 145), (-0.24, -0.4, 0.81), (0.75, 0.2, -0.42), "loose"),
        Hand((-36, -28, 111), (0.26, -0.86, -0.3), (0.88, -0.17, 0.14), "loose"),
    ),
}
leap = {
    0: home,
    9: (2, -1, -1.5, 4, *still, *still, *still, *still),
    18: (0, 0, 0.4, 1, *still, *still, *still, *still),
    26: (-2, 1, -0.5, -3, *still, *still, *still, *still),
    34: (0, -1, -4, -17, -5, -3, 5, *still, 6, 1, -26, *still),
    41: (-3, -1, -12, -36, -12, -4, 0, *still, 0, 0, -43, *still),
    45: (-5, 4, -6, -55, -12, -4, 0, 0, 0, 3.96, 0, 0, -43, 12, 0, -11),
    # Push upward first, then tuck both heels as he travels over the leaves.
    49: (-7, 7, 11, -91, -4, 2, 15, -4, 3, 20, 24, -6, -70, 23, 1, -53),
    55: (-8, 13, 35, -119, 14, -6, 54, -22, 12, 63, 39, -6, -119, 42, 0, -107),
    63: (-10, 44, 40, -141, 17, 7, 93, -32, 38, 99, 41, -1, -145, 37, 0, -136),
}


# After the repair the goodbye is quieter. Breathe in, put a hand over
# the waistcoat and give the player one last look as the light goes out.
quiet = {
    0: None,
    11: Pose(
        (-1, 3, 6),
        (-2, 6, 3),
        (3, 7, -3, 0),
        Hand((-19, -24, 112), (0.63, -0.84, 0.32), (0.49, 0.46, 0.56), "loose"),
        Low(5, 2, 9),
    ),
    23: POSES["Touched"],
    34: POSES["Touched"]._replace(
        chest=(4, 4, 10),
        head=(14, 5, 4),
        shoulders=(-4, 9, -10, 0),
        right=heart._replace(wrist=(-11, -29, 126)),
    ),
    48: POSES["Touched"]._replace(head=(0, 9, 2)),
    63: POSES["Touched"]._replace(head=(-4, 6, 4), shoulders=(0, 11, -7, 1)),
}

# Keep the elbow forward and the bent arm across the waist. Match the
# right ring pad to the same scorched edge as it rolls between the two pats.
pat = Pose(
    (7, 3, -16),
    (15, -6, 34),
    (12, 22, 10, 14),
    Hand((-0.56, -28.65, 123.54), (0.93, 0.51, 0.10), (-0.24, 1, 0.15), "heart", (-20, -6, -21)),
    Hand((-10, -30, 111), (0.80, -0.28, -0.55), (0.2, 0.92, -0.43), "loose", (-19, 0, -24)),
    (-3, -5, 4),
)
press = pat._replace(
    chest=(9, 6, -18),
    shoulders=(15, 23, 7, 16),
    head=(18, -3, 31),
    left=pat.left._replace(wrist=(-8, -34, 107), shape="hang"),
    right=pat.right._replace(wrist=(-2.40, -30.03, 121.25), aim=(0.95, 0.47, 0.16), palm=(-0.24, 1, 0.27)),
)
ready = Pose(
    (2, -3, -9),
    (10, -6, 28),
    (16, 13, 16, 9),
    Hand((-14, -33, 137), (0.72, -0.43, 0.77), (0.81, 0.52, -0.16), "steady", (-21, 3, -26)),
    pat.left._replace(wrist=(-11, -32, 115), shape="reach"),
    (-5, 1, 2),
)
# Give the eyes room above the glasses. See the flame with both eyes,
# drop the chin into the pats, then let the eyes lead the turn back.
sleeve = {
    0: None,
    8: Pose((1, -2, -4), (4, -2, 10), (0, 3, 5, 2), Low(3, 2, 7), Low(8, 5, 12)),
    16: Pose(
        (4, -3, -9),
        (10, -4.5, 20),
        (5, 6, 12, 9),
        Low(7, 4, 15),
        pat.left._replace(wrist=(-18, -24, 104), aim=(0.48, -0.54, -0.84), palm=(0.69, 0.61, -0.12)),
    ),
    22: Pose(
        (-6, -7, -8),
        (5, -5.5, 17),
        (17, 11, 20, 6),
        Hand((-25, -29, 123), (0.34, -1, 0.4), (0.69, -0.2, -0.8), "reach"),
        pat.left._replace(wrist=(-15, -34, 121), shape="stop", palm=(0.20, 0.54, -0.88)),
    ),
    29: ready,
    34: pat._replace(head=(14, -7, 35), right=pat.right._replace(wrist=(-4, -36, 128))),
    37: pat,
    39: pat._replace(head=(16, -5, 33)),
    45: ready._replace(
        head=(7, -6, 25),
        chest=(1, -1, -11),
        right=ready.right._replace(wrist=(-9, -37, 133), aim=(0.87, 0.22, 0.47), palm=(0.26, 1, 0.02)),
    ),
    48: press._replace(head=(12, -4, 33), right=press.right._replace(wrist=(-5, -35, 125))),
    50: press,
    55: press._replace(head=(19, -2, 30)),
    61: pat._replace(head=(15, -4, 34), right=pat.right._replace(wrist=(-5, -35, 119), shape="loose")),
    70: Pose(
        (5, 1, -13),
        (9, -2, 20),
        (6, 11, 13, 9),
        Hand((-13, -31, 110), (0.79, -0.44, -0.26), (0.67, 0.69, -0.07), "loose"),
        pat.left._replace(wrist=(-12, -27, 108), shape="hang"),
        (-4, -2, 4),
    ),
    80: Pose(
        (4, -3, -9),
        (-1, 4, 11),
        (0, 7, 7, 3),
        Low(12, 2, 21),
        pat.left._replace(wrist=(-14, -25, 107), shape="hang", aim=(0.63, -0.36, -0.73)),
    ),
    92: RESTS["RestCaught"],
}
SEQUENCES = {
    "Arrive": (arrive, landing),
    "Depart": (depart, leap),
    "Farewell": (quiet, {0: home, 32: (2, 0, -1.5, 1, *home[4:]), 63: home}),
    "Sleeve": (
        sleeve,
        {
            0: home,
            16: (-2, 0, -1, 0, *home[4:]),
            22: (-4, 1, -1.5, 3, *home[4:]),
            37: (2, -1, -2, -4, *home[4:]),
            45: (0, 0, -1, -2, *home[4:]),
            51: (3, -1, -3, -6, *home[4:]),
            68: (2, 0, -1, -3, *home[4:]),
            92: home,
        },
    ),
}


def curve(keys):
    """Non-uniform cubic Hermite. Keep reversals and flat sections free of overshoot."""
    times = list(keys)
    values = np.asarray(list(keys.values()))
    dt = np.diff(times)
    slopes = np.diff(values, axis=0) / dt.reshape((-1,) + (1,) * (values.ndim - 1))
    tangent = np.zeros_like(values, dtype=float)
    a, b = slopes[:-1], slopes[1:]
    np.divide(2 * a * b, a + b, out=tangent[1:-1], where=a * b > 0)

    def at(frame):
        i = min(len(times) - 2, bisect_right(times, frame) - 1)
        t = (frame - times[i]) / dt[i]
        s = t * t * (3 - 2 * t)
        return (
            values[i] * (1 - s)
            + values[i + 1] * s
            + ((1 - t) * tangent[i] - t * tangent[i + 1]) * (dt[i] * t * (1 - t))
        )

    return at


def leg(world, local, side, ankle, shoe, yaw):
    """Two-link IK with a swivelling knee pole. Preserve boot orientation at contact."""
    thigh, calf, foot = (name + "_" + side for name in ("thigh", "calf", "foot"))
    start, middle, end = (BASE[n].translation for n in (thigh, calf, foot))
    u, v = middle - start, end - middle
    hip = (world["pelvis"] @ IDLE[thigh]).translation
    target = end + V(ankle) - hip
    line = target.normalized()
    length = target.length
    assert abs(u.length - v.length) < length < u.length + v.length, (side, length, u.length + v.length)
    d = (length**2 + u.length_squared - v.length_squared) / (2 * length)
    bend = u - u.project(end - start)
    pole = turn(z=0.55 * yaw + 0.45 * shoe[2]) @ bend
    upper = line * d + (pole - pole.project(line)).normalized() * sqrt(u.length_squared - d * d)
    lower = target - upper
    for n, q in (
        (thigh, basis(upper, lower) @ basis(u, v).inverted()),
        (calf, basis(lower, -upper) @ basis(v, -u).inverted()),
        (foot, turn(*shoe)),
    ):
        m = world[parent[n]] @ IDLE[n]
        world[n] = M.LocRotScale(m.translation, q @ BASE[n].to_quaternion(), None)
        local[n] = world[parent[n]].inverted() @ world[n]
    assert (world[foot].translation - end - V(ankle)).length < 0.001


def sequence(name):
    poses, travel = SEQUENCES[name]
    quats = {}
    for frame, spec in poses.items():
        try:
            local = solve(spec or REST)[0]
        except AssertionError:
            print(name, frame, "unreachable wrist")
            raise
        rotations = np.array([tuple(local[n].to_quaternion()) for n in parent])
        if quats:
            previous = quats[next(reversed(quats))]
            rotations[(rotations * previous).sum(axis=1) < 0] *= -1
        quats[frame] = rotations
    torso, feet = curve(quats), curve(travel)
    for frame in range(max(poses) + 1):
        local = {
            n: M.LocRotScale(IDLE[n].translation, Q(q).normalized(), None)
            for n, q in zip(parent, torso(frame), strict=True)
        }
        world = {"None": BASE["None"], "root": BASE["root"]}
        path = feet(frame)
        world["pelvis"] = M.LocRotScale(
            BASE["pelvis"].translation + V(path[:3]), turn(z=path[3]) @ BASE["pelvis"].to_quaternion(), None
        )
        local["pelvis"] = BASE["root"].inverted() @ world["pelvis"]
        try:
            leg(world, local, "r", path[4:7], path[10:13], path[3])
            leg(world, local, "l", path[7:10], path[13:16], path[3])
        except AssertionError:
            print(name, frame, "unreachable ankle")
            raise
        for n, p in parent.items():
            world[n] = world[p] @ local[n]
        yield local, world


def export(name, samples):
    tracks = {}
    for bone in parent:
        track = []
        for local, _ in samples:
            m = flip @ local[bone] @ flip
            q = m.to_quaternion()
            quat = [q.x, q.y, q.z, q.w]
            if track and sum(a * b for a, b in zip(track[-1][1], quat, strict=True)) < 0:
                quat = [-v for v in quat]
            track.append([list(m.translation), quat, src["frames"][0][bone][2]])
        tracks[bone] = track
    (out / f"{name}.json").write_text(json.dumps(tracks, separators=(",", ":"), allow_nan=False))


def playback(samples):
    """Interpolate the exported local bone transforms at 120 Hz, including the endpoints."""
    for i, (local, world) in enumerate(samples):
        yield i, world
        if i + 1 == len(samples):
            break
        following = samples[i + 1][0]
        for fraction in (0.25, 0.5, 0.75):
            pose = {"None": BASE["None"]}
            for bone, p in parent.items():
                pose[bone] = pose[p] @ local[bone].lerp(following[bone], fraction)
            yield i + fraction, pose


def check_travel(name, samples, skin):
    """Check both sides of the leap against the Rev02 room and the floor."""
    from mathutils.bvhtree import BVHTree

    obj = bpy.data.objects["Wyatt"]
    mesh = obj.data
    groups = [g.name for g in obj.vertex_groups]
    bone = [groups[max(v.groups, key=lambda g: g.weight).group] for v in mesh.vertices]
    legs = []
    for side in ("_l", "_r"):
        ids = {
            i
            for i, b in enumerate(bone)
            if b.endswith(side) and b.startswith(("thigh", "calf", "foot", "ball"))
        }
        faces = [tuple(t.vertices) for t in mesh.loop_triangles if ids.issuperset(t.vertices)]
        assert faces
        legs.append(faces)

    # From the live mesh transform to the hinge. Unreal Y is reversed in
    # Blender. Include the proud latch and a margin on both door faces.
    def yaw(angle):
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])

    stand = np.array([1105, 120, 1])
    hinge = np.array([1081.8, 12, 152.196])
    facing = np.diag([1, -1, 1]) @ yaw(10.751)
    opened = yaw(-100)
    # Conservative world-space bounds (centre, half extents) from the level.
    # The TV includes its controls, and the stand includes the pot riser.
    fixtures = {
        "plant": ([1105.2, 51.08, 69.74], [21.6, 20.94, 18.24]),
        "stand": ([1105, 50, 25.82], [22.6, 17.6, 25.82]),
        "TV": ([1165, 205, 66], [26, 55, 66]),
        "door": ([23.2, 0.3, 29], [23.45, 2.5, 29.15]),
    }
    nearest = dict.fromkeys(fixtures, float("inf"))
    for i, world in playback(samples):
        if not float(i).is_integer():
            assert not list(skin.collisions(world)), (name, i, "between poses")
        points = skin.vertices(world)
        scene = points @ facing + stand
        for label, (centre, extent) in fixtures.items():
            local = (scene - hinge) @ opened if label == "door" else scene
            margin = float((np.abs(local - centre) - extent).max(axis=1).min())
            nearest[label] = min(nearest[label], margin)
            assert margin > 1, (name, i, label, margin)
        assert scene[:, 1].min() > 10, (name, i, "case")
        assert scene[:, 2].min() > -0.1, (name, i, "floor")
        left, right = (BVHTree.FromPolygons(points.tolist(), t, all_triangles=True) for t in legs)
        assert not left.overlap(right), (name, i, "legs")
    print(f"{name} clearance in cm:", {label: round(d, 2) for label, d in nearest.items()})


def build():
    scene = bpy.context.scene
    editable = "--action" in sys.argv
    if editable:
        arm.animation_data_clear()
        scene.timeline_markers.clear()
        scene.render.fps = 30
    skin = None
    if "--check" in sys.argv:
        from wyatt_check_acting import Skin

        skin = Skin()
    frame = 1
    for name in SEQUENCES:
        samples = list(sequence(name))
        if skin:
            hits = [(i, hit) for i, (_, world) in enumerate(samples) for hit in skin.collisions(world)]
            assert not hits, (name, hits)
            if name in ("Arrive", "Depart"):
                check_travel(name, samples, skin)
        if editable:
            scene.timeline_markers.new(name, frame=frame)
            for i, (_, world) in enumerate(samples):
                apply_pose(world, frame + i)
            frame += len(samples)
        export(name, samples)
        print(f"Wyatt {name}: {len(samples)} samples, {len(parent)} tracks")
    if editable:
        arm.animation_data.action.name = "Wyatt | Encounters"
        scene.frame_start = 1
        scene.frame_end = frame - 1
        scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "Encounters.blend"), copy=True)


if __name__ == "__main__":
    build()
