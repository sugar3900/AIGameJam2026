"""Bake Wyatt's right hand to the moving glasses in Blender, in centimetres."""

import json
import sys
from math import radians, sqrt
from pathlib import Path

import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from wyatt_accessories import controls, slipped
from wyatt_acting import IDLE
from wyatt_acting import solve as solve_body
from wyatt_body_poses import REST
from wyatt_flyaways import animate_wisps
from wyatt_rig import M, Q, V, arm, basis, flip, out, parent, pose, ref, src, turn
from wyatt_static import bind_curls, pose_curls

# Match the relaxed hands either side of the two absolute clips. The idle
# underneath has a much narrower stance and cuts through the coat tails.
REST_LOCAL = solve_body(REST)[0]
LOWERED = {
    n: (REST_LOCAL[n].to_quaternion() @ m.to_quaternion().inverted(), m.to_quaternion())
    for n, m in IDLE.items()
    if n.endswith(("_l", "_r"))
    and n.startswith(("upperarm_", "lowerarm_", "hand_", "index_", "middle_", "ring_", "pinky_", "thumb_"))
}


def ease(f, a, b):
    u = max(0, min(1, (f - a) / (b - a)))
    return u * u * (3 - 2 * u)


def solve(f, quiet=False):
    def beat(a, b, c, d):
        return ease(f, a, b) - ease(f, c, d)

    if quiet:
        # Let the pad rest against the wrap while he waits for a missing spark.
        shock = flinch = shy = 0
        reach = beat(9, 29, 50, 83)
        slip = 0.65 * beat(1, 15, 31, 42)
        inspect = beat(51, 67, 81, 104)
        look = beat(55, 69, 80, 97)
    else:
        inspect = look = 0
        shock = beat(1, 8, 9, 25)
        reach = beat(25, 51, 79, 119)
        flinch = beat(69, 74, 76, 92)
        shy = beat(87, 108, 125, 151)
        slip = beat(10, 28, 57, 69)
    # Work in component space. Keep the original root, feet, hip shift and breathing.
    world = pose(src["frames"][f])
    local = {n: world[p].inverted() @ world[n] for n, p in parent.items()}

    arm_weight = beat(7, 28, 82, 107) if quiet else beat(25, 51, 92, 121)
    for bone, (offset, reference) in LOWERED.items():
        base = local[bone]
        rotation = base.to_quaternion()
        hang = offset @ rotation.slerp(reference, 0.28)
        # The arm solve below already blends its result. Release the correction
        # on metacarpals too, to preserve the original pad and wrap alignment.
        if bone.endswith("_r") and "_metacarpal_" in bone:
            hang = hang.slerp(rotation, arm_weight)
        local[bone] = M.LocRotScale(base.translation, hang, None)

    def apply(n, rot, weight=1):
        m = world[parent[n]] @ local[n]
        if rot is not None:
            m = M.LocRotScale(m.translation, m.to_quaternion().slerp(rot, weight), None)
            local[n] = world[parent[n]].inverted() @ m
        world[n] = m

    def add(n, r):
        apply(n, r @ (world[parent[n]] @ local[n]).to_quaternion())

    for i in range(1, 6):
        add(
            "spine_0" + str(i),
            turn(
                -1.35 * shock + 0.6 * reach - 0.42 * flinch + 0.75 * shy,
                0.55 * flinch - 0.42 * shy,
                0.95 * reach - 0.6 * look,
            ),
        )
    for side, sign in [("r", 1), ("l", -1)]:
        add(
            "clavicle_" + side,
            turn(
                0,
                sign * (10 * shock + 5 * flinch + 4 * shy + reach * (4 if sign == 1 else 0)),
                sign * 3 * shock,
            ),
        )
    add("neck_01", turn(-2 * shock + 2 * reach + 2.4 * look, 3 * flinch + 1.6 * look, -2 * reach - 2 * look))
    apply("neck_02", None)
    add(
        "head",
        turn(
            3 * shock - 3.25 * reach - 2 * flinch + 2 * shy + 6.2 * look,
            -3 * reach + 4 * flinch - 7 * shy + 5 * look,
            -3 * reach + 4 * flinch - 8 * look,
        ),
    )
    add("upperarm_l", turn(-5 * shock, -8 * shock - 5 * flinch))
    add("lowerarm_l", turn(-8 * shock - 6 * shy))
    add("upperarm_r", turn(-6 * shock, 7 * shock))
    add("lowerarm_r", turn(-10 * shock))
    apply("hand_r", None)
    if arm_weight:
        # Form the finger pose in hand space first. The nail and pad travel with the distal phalanx.
        A, B, H = "upperarm_r", "lowerarm_r", "hand_r"

        def rest(n):
            return ref[n].translation

        shoulder = world[A].translation
        wrist = rest(H)
        tip = V((-49.35, -2.09, 80.03))
        # A mildly flexed index; rotate the other fingers towards the palm.
        spread = -0.16 * inspect if quiet else beat(71, 81, 83, 99)
        for digit, angles in [
            ("index", (0, 0, 0)),
            ("middle", (32, 57, 22)),
            ("ring", (40, 64, 27)),
            ("pinky", (48, 64, 30)),
            ("thumb", (29, 19, 18)),
        ]:
            for i, angle in enumerate(angles, 1):
                n = f"{digit}_0{i}_r"
                bend = Q(
                    V((0.12, -1, 0.18) if digit == "thumb" else (-0.87, -0.31, 0.44)).normalized(),
                    radians(
                        (
                            angle
                            + (19 if digit == "index" else 0)
                            * ease(f, 84 if quiet else 78, 99 if quiet else 94)
                        )
                        * (1 - 0.46 * spread)
                    ),
                )
                if i == 1:
                    fan = {"index": 6, "middle": 2, "ring": -2, "pinky": -7, "thumb": 0}
                    bend = Q(V((-0.38, 0.9, 0.12)).normalized(), radians(fan[digit] * spread)) @ bend
                r = ref[parent[n]].inverted() @ M.LocRotScale(rest(n), bend @ ref[n].to_quaternion(), None)
                local[n] = local[n].lerp(r, arm_weight)
        bridge = V((-0.94, -9.19, 163.0))
        target = world["head"] @ ref["head"].inverted() @ bridge.lerp(slipped(bridge), slip)
        # The bent elbow swings out on the approach and follows through after the zap.
        retreat = 0 if quiet else beat(72, 82, 84, 111)
        low = 1 - (beat(8, 30, 82, 105) if quiet else beat(26, 55, 83, 117))
        aimed = (
            basis((0.49, 0.49, 0.75), (-1, 0.0, 0))
            @ basis(tip - wrist, rest("index_01_r") - rest("pinky_01_r")).inverted()
        )
        hand = turn(4 * low + 17 * retreat, -20 * retreat, -12 * retreat) @ aimed
        if quiet:
            # Turn the pad towards his eyes as the other fingers curl loosely into the palm.
            hand = turn(51 * inspect, -8 * inspect, -7 * inspect) @ hand
        dest = target - hand @ (tip - wrist) + V((0.56, -0.62, 0.06))
        dest += V((-3, -5, -6)) * low
        if quiet:
            # Move into the space beside his cheek. Keep the hand independent
            # of the head turn during the inspection, with a small wrist settle.
            study = V((-13.8, -41.0, 151.5)) - hand @ (tip - wrist)
            study += V((0.6, 0.35, 0.85)) * beat(62, 73, 77, 88)
            dest = dest.lerp(study, inspect)
        else:
            # A short break at contact before the hand falls away from his face.
            dest += V((-1.12, -0.86, -0.84)) * beat(69, 73, 74, 83)
            dest = dest.lerp(target + V((-20, -10, -20)), retreat)
        u, v = rest(B) - rest(A), wrist - rest(B)
        axis = (dest - shoulder).normalized()
        dist = min((dest - shoulder).length, u.length + v.length - 0.1)
        h = (dist * dist + u.length_squared - v.length_squared) / (2 * dist)
        pole = V((-10 - 5 * retreat, -13, -21))
        if quiet:
            pole = pole.lerp(V((-5, 10, -25)), inspect)
        elbow = (
            shoulder + axis * h + (pole - axis * pole.dot(axis)).normalized() * sqrt(u.length_squared - h * h)
        )
        lower = shoulder + axis * dist - elbow
        upper = elbow - shoulder
        qa = basis(upper, lower) @ basis(u, (0, -1, 0)).inverted()
        qb = basis(lower, -upper) @ basis(v, (0, -1, 0)).inverted()
        # Distribute wrist roll over the forearm.
        delta = qb.inverted() @ hand
        if delta.w < 0:
            delta.negate()
        twist = Q((delta.w, *(V(delta[1:]).project(v)))).normalized()
        before = local.copy()

        def override(n, r):
            m = world[parent[n]].inverted() @ M.LocRotScale(
                world[n].translation, r @ ref[n].to_quaternion(), None
            )
            local[n] = M.LocRotScale(local[n].translation, m.to_quaternion(), None)
            apply(n, None)

        override(A, qa)
        override(B, qb)
        override(H, hand)
        for j in (1, 2):
            n = "lowerarm_twist_0" + str(j) + "_r"
            override(n, qb @ Q().slerp(twist, (3 - j) / 3))
        for n in [A, B, H, "lowerarm_twist_01_r", "lowerarm_twist_02_r"]:
            local[n] = before[n].lerp(local[n], arm_weight)
    for n in parent:
        apply(n, None)
    return local, world, slip


def bake(quiet=False):
    rotations = {}
    previous = {}
    assert abs(src["duration"] * 30 + 1 - len(src["frames"])) < 0.001
    for f in range(len(src["frames"])):
        local, _, _ = solve(f, quiet)
        for n, m in local.items():
            q = (flip @ m @ flip).to_quaternion()
            if n in previous:
                q.make_compatible(previous[n])
                assert q.rotation_difference(previous[n]).angle < radians(16), (n, f)
            previous[n] = q
            rotations.setdefault(n, []).append((q.x, q.y, q.z, q.w))
    # The editor duplicates the idle, so preserve unmodified tracks exactly.
    tracks = {
        n: keys
        for n, keys in rotations.items()
        if any(
            abs(Q(k).normalized().dot(Q(frame[n][1]).normalized())) < 0.999999
            for k, frame in zip(keys, src["frames"])
        )
    }
    (out / ("QuietPush.json" if quiet else "PushGlasses.json")).write_text(json.dumps(tracks))
    print("Changed tracks", list(tracks))


def charge(f):
    # Hold the charge through the slip and the reach. The spark adds a
    # final kick, then the tips relax just before the main locks.
    weight = ease(f, 0, 11)
    lift = 0.84 * ease(f, 1, 8) + 0.16 * ease(f, 69, 73) - ease(f, 76, 106)
    tips = 0.82 * ease(f, 3, 11) + 0.18 * ease(f, 70, 75) - ease(f, 78, 101)
    return weight * lift, weight * tips


def save_action(quiet=False):
    """Save editable FK keys for inspecting the IK bake without touching the source rig."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, 111 if quiet else 153
    scene.render.fps, scene.render.fps_base = 30, 1
    scene.timeline_markers.clear()
    markers = (
        [
            (15, "Slip"),
            (30, "Touch"),
            (42, "Wait"),
            (51, "Withdraw"),
            (67, "Inspect"),
            (80, "Look back"),
            (107, "Relax"),
        ]
        if quiet
        else [
            (8, "Startle"),
            (11, "Curl tips"),
            (28, "Slip"),
            (55, "Touch"),
            (69, "Spark"),
            (75, "Discharge peak"),
            (106, "Hair at rest"),
            (82, "Recoil"),
            (108, "Recover"),
        ]
    )
    for frame, label in markers:
        scene.timeline_markers.new(label, frame=frame)
    arm.animation_data_clear()
    glasses = bpy.data.objects["Glasses"]
    hair = bpy.data.objects["Wyatt • Hair"]
    for ob in [glasses, hair]:
        if ob.data.shape_keys:
            ob.data.shape_keys.animation_data_clear()
    controls(glasses)
    body = list(arm.pose.bones.keys())
    if not quiet:
        rotations = bind_curls(hair, arm)
    motion = []
    prev = {}
    for f in range(scene.frame_end + 1):
        _, world, slip = solve(f, quiet)
        for name in body:
            b = arm.pose.bones[name]
            m = world[b.name] @ ref[b.name].inverted() @ b.bone.matrix_local
            if b.parent:
                p = b.parent.name
                m = ref[p] @ world[p].inverted() @ m
            basis = b.bone.matrix_local.inverted() @ m
            q = basis.to_quaternion()
            if b.name in prev:
                q.make_compatible(prev[b.name])
            prev[b.name] = q
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = q
            b.location = basis.translation
            b.keyframe_insert(data_path="rotation_quaternion", frame=f, group=b.name)
            b.keyframe_insert(data_path="location", frame=f, group=b.name)
        if not quiet:
            motion.append(charge(f))
            pose_curls(arm, rotations, *motion[-1], frame=f)
        key = glasses.data.shape_keys.key_blocks["GlassesSlip"]
        key.value = slip * ease(f, 0, 16 if quiet else 11)
        key.keyframe_insert(data_path="value", frame=f)
    arm.animation_data.action.name = "Wyatt | Quiet push" if quiet else "Wyatt | Push glasses"
    if not quiet:
        animate_wisps(hair, arm, motion)
    scene.frame_set(70 if quiet else 62)
    filename = "QuietPush.blend" if quiet else "PushGlasses.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / filename), copy=True)


if __name__ == "__main__":
    quiet = "--quiet" in sys.argv
    bake(quiet)
    if "--action" in sys.argv:
        save_action(quiet)
