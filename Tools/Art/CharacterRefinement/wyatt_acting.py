"""Build Wyatt's dialogue body poses as local rotations over the moving idle.

Run in Blender with the original Wyatt.blend open. --action writes an editable
pose library copy. The body export does not read or write facial shape keys.
"""

import json
import sys
from math import atan2, cos, isfinite, radians, sin, sqrt
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wyatt_body_poses import (
    ACCENTS,
    GRIPS,
    GUIDES,
    POSES,
    REST,
    RESTS,
    RIGHT_LEAD,
    VIA,
    Low,
)
from wyatt_rig import M, Q, V, arm, basis, flip, out, parent, pose, ref, src, turn

DEST = HERE.parents[2] / "Content/ICanFixHim/Data/Gestures"
BASE = pose(src["frames"][0])
IDLE = {n: BASE[p].inverted() @ BASE[n] for n, p in parent.items()}


def rest(n):
    return ref[n].translation


def shape_hand(local, side, grip, forward, radial, normal):
    """Cup the palm, fan at the knuckles, then curl around the transverse axis."""
    sign = 1 if side == "r" else -1

    def bend(n, q):
        # Apply a relative rotation about a bind-space axis, keeping parent curl.
        local[n] = ref[parent[n]].inverted() @ M.LocRotScale(rest(n), q @ ref[n].to_quaternion(), None)

    for digit, (mcp, pip, dip, spread), arch in zip(
        ("index", "middle", "ring", "pinky"), grip.fingers, (0, 0, 0.43, 1), strict=True
    ):
        bend(f"{digit}_metacarpal_{side}", Q(radial, radians(sign * grip.arch * arch)))
        for j, amount in enumerate((mcp, pip, dip), 1):
            q = Q(radial, radians(sign * amount))
            if j == 1:
                q = Q(normal, radians(-sign * spread)) @ q
            bend(f"{digit}_0{j}_{side}", q)

    # Aim successive segments, retaining the rotation inherited from the saddle.
    accumulated = Q()
    for j, (open_deg, oppose_deg) in enumerate(grip.thumb, 1):
        name = f"thumb_0{j}_{side}"
        a, b = radians(open_deg), radians(oppose_deg)
        goal = (forward * cos(a) + radial * sin(a)) * cos(b) + normal * sin(b)
        direction = (
            rest(f"thumb_0{j + 1}_{side}") - rest(name) if j < 3 else rest(name) - rest(f"thumb_02_{side}")
        )
        q = direction.rotation_difference(accumulated.inverted() @ goal)
        bend(name, q)
        accumulated = accumulated @ q


def wrist_limit(q, upper, lower, forward, radial, normal, shape, sign):
    """Allow palm flexion without the same amount of side-bend."""
    fore = q.inverted() @ lower.normalized()
    across = fore.dot(radial)
    flex = fore.dot(normal)
    side_limit = sin(radians(16 if across < 0 else 20))
    flex_limit = sin(radians({"stop": 46, "steady": 41, "heart": 36, "rest": 36}.get(shape, 29)))
    # Allow a greater opening for the stop palm than for a relaxed hand.
    x = max(-side_limit, min(side_limit, across))
    y = max(-flex_limit, min(flex_limit, flex))
    z = sqrt(1 - x * x - y * y)
    clamped = forward * z + radial * x + normal * y
    q = q @ clamped.rotation_difference(fore)
    # Compare the thumb side to the plane of the bent elbow. Undo wrist
    # flexion for the measurement so a cupped hand is not counted as twist.
    axis = lower.normalized()
    neutral = (-upper + upper.project(axis)).normalized()
    thumb_side = (q @ forward).rotation_difference(axis) @ (q @ radial)
    roll = sign * atan2(axis.dot(neutral.cross(thumb_side)), neutral.dot(thumb_side))
    allowed = max(radians(-80), min(roll, radians(82)))
    return Q(axis, sign * (allowed - roll)) @ q


def solve(spec):
    local = IDLE.copy()
    world = BASE.copy()

    def orient(n, rotation=None):
        m = world[parent[n]] @ local[n]
        if rotation is not None:
            m = M.LocRotScale(m.translation, rotation, None)
            local[n] = world[parent[n]].inverted() @ m
        world[n] = m

    def rotate(n, ang):
        orient(n, turn(*ang) @ (world[parent[n]] @ local[n]).to_quaternion())

    def bind(n, rotation):
        orient(n, rotation @ ref[n].to_quaternion())

    # Oppose the pelvis-side tilt higher in the chest. The feet stay planted
    # and a shoulder can lead without dragging the head along with it.
    for i, (w, k) in enumerate(
        zip((0.16, 0.21, 0.21, 0.21, 0.21), (0.53, 0.47, -0.23, -0.34, -0.43), strict=True), 1
    ):
        rotate(f"spine_0{i}", V(spec.chest) * w + V(spec.curve) * k)
    correction = (
        turn(*spec.head) @ BASE["spine_05"].to_quaternion() @ world["spine_05"].to_quaternion().inverted()
    )
    for bone, w in (("neck_01", 0.28), ("neck_02", 0.19), ("head", 0.53)):
        orient(bone, Q().slerp(correction, w) @ (world[parent[bone]] @ local[bone]).to_quaternion())
    for i, (side, sign, goal) in enumerate((("r", 1, spec.right), ("l", -1, spec.left))):
        lift, roll = spec.shoulders[i * 2 : i * 2 + 2]
        rotate("clavicle_" + side, (0, sign * lift, sign * roll))
        a, b, h = ("upperarm_" + side, "lowerarm_" + side, "hand_" + side)
        orient(a)

        def reflect(v, sign=sign):
            return V((v[0] * sign, v[1], v[2]))

        forward = (rest("middle_01_" + side) - rest(h)).normalized()
        edge = rest("index_01_" + side) - rest("pinky_01_" + side)
        normal = edge.cross(forward).normalized() * sign
        radial = forward.cross(normal) * sign
        if isinstance(goal, Low):
            # Keep a hanging arm under gravity as the collar and ribs turn.
            # Guide the elbow past the coat rather than swinging it with the clavicle.
            shoulder = world[a].translation
            u, v = rest(b) - rest(a), rest(h) - rest(b)
            active = goal.bend / 30
            elbow_x = (3.5 if sign < 0 else 0) - sign * (22.5 + 0.4 * goal.out + 0.9 * active)
            elbow_y = shoulder.y * 0.38 + 3.7 - 0.52 * goal.forward
            upper = V((elbow_x - shoulder.x, elbow_y - shoulder.y, -27)).normalized() * u.length
            lower = (
                reflect((-4.8 + 10 * active, -9.6 - 10 * active, -21 + 11 * active)).normalized() * v.length
            )
            qa = basis(upper, lower) @ basis(u, (0, -1, 0)).inverted()
            qb = basis(lower, -upper) @ basis(v, (0, -1, 0)).inverted()
            qh = (
                basis(reflect((-0.12 + 0.43 * active, -0.48 - 0.49 * active, -1)), reflect((-0.44, -1, 0.22)))
                @ basis(forward, edge).inverted()
            )
            qh = wrist_limit(qh, upper, lower, forward, radial, normal, "hang", sign)
            shape = "hang"
        else:
            shape = goal.shape
            across = reflect(V(goal.aim).cross(V(goal.palm)))
            qh = basis(reflect(goal.aim), across) @ basis(forward, edge).inverted()
            target = reflect(goal.wrist) - world[a].translation
            u, v = rest(b) - rest(a), rest(h) - rest(b)
            length = target.length
            assert abs(u.length - v.length) < length < u.length + v.length, (side, goal.wrist, length)
            line = target.normalized()
            pole = reflect(goal.pole)
            d = (length**2 + u.length_squared - v.length_squared) / (2 * length)
            upper = line * d + (pole - line * pole.dot(line)).normalized() * sqrt(u.length_squared - d * d)
            lower = target - upper
            qh = wrist_limit(qh, upper, lower, forward, radial, normal, goal.shape, sign)
            qa = basis(upper, lower) @ basis(u, (0, -1, 0)).inverted()
            qb = basis(lower, -upper) @ basis(v, (0, -1, 0)).inverted()
        bind(a, qa)
        bind(b, qb)
        bind(h, qh)
        delta = qb.inverted() @ qh
        if delta.w < 0:
            delta.negate()
        twist = Q((delta.w, *V(delta[1:]).project(v))).normalized()
        for j in (1, 2):
            bind(f"lowerarm_twist_0{j}_{side}", qb @ Q().slerp(twist, (3 - j) / 3))
        shape_hand(local, side, GRIPS[shape], forward, radial, normal)
    for n in parent:
        orient(n)
    return local, world


def apply_pose(world, frame=None):
    for bone in arm.pose.bones:
        n = bone.name
        m = world[n] @ ref[n].inverted() @ bone.bone.matrix_local
        if bone.parent:
            p = bone.parent.name
            m = ref[p] @ world[p].inverted() @ m
        bone.matrix_basis = bone.bone.matrix_local.inverted() @ m
        if frame is not None:
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=n)
            bone.keyframe_insert(data_path="location", frame=frame, group=n)


# Maximum travel in frames at 30 fps. A point has a quick attack, a release
# lets the forearms fall under their own weight. The rests have distinct
# lengths so a quiet exchange does not mark out a regular beat.
TRAVEL = {
    "Flinch": 10,
    "Alarm": 15,
    "Defend": 21,
    "Catch": 20,
    "PullBack": 10,
    "Bright": 23,
    "Dip": 22,
    "Remember": 28,
    "Nod": 16,
    "HoldBreath": 26,
    "Firm": 32,
    "Steady": 26,
    "Still": 29,
    "Reason": 27,
    "PointBeat": 12,
    "Trace": 19,
    "FidgetRoll": 23,
    "Confide": 34,
    "Shy": 40,
    "Lean": 37,
    "Listen": 32,
    "Relief": 38,
    "Touched": 31,
    "Breathe": 34,
    "Shrink": 33,
    "Read": 30,
    "ReadAcross": 26,
    "ReadFine": 23,
    "WatchReach": 27,
    "WatchPoint": 19,
    "WatchTrace": 21,
    "Gauge": 31,
    "WatchSpark": 22,
    "Turn": 27,
    "Hands": 32,
    "Wonder": 36,
    "LookCloser": 28,
    "LookUp": 30,
    "Handoff": 35,
    "PleadSoft": 29,
    "ApologySoft": 30,
    "Rest": 33,
    "RestShy": 41,
    "RestCaught": 38,
    "RestWarm": 39,
    "RestAttentive": 36,
    "RestGuarded": 32,
    "RestHeavy": 46,
    "RestEasy": 42,
    "RestSteady": 38,
}


def timed_keys(keys):
    resolved = []
    for frame, name, amount in keys:
        if resolved:
            prev, hold, weight = resolved[-1]
            travel = TRAVEL.get(name, 32)
            if VIA.get(hold) != VIA.get(name):
                # Leave room for the hand to clear the other arm.
                travel = max(travel, 40)
            if (name, amount) != (hold, weight) and frame - prev > travel + 5:
                resolved.append([frame - travel, hold, weight])
        resolved.append([frame, name, amount])
    return resolved


def export():
    lines = json.loads(Path(__file__).with_suffix(".json").read_text())
    script = json.loads((DEST.parent / "Dialogue/wyatt.json").read_text())["nodes"]
    speech = json.loads((DEST.parent / "Speech/wyatt.json").read_text())
    attention = json.loads((HERE / "wyatt_attention.json").read_text())
    used = set()
    scored = set()
    for node, tracks in lines.items():
        for line, keys in tracks.items():
            text = script[node]["lines"][int(line)]
            assert int(line) >= 0 and keys, (node, line)
            assert "{gesture:PushGlasses}" not in text and "{gesture:QuietPush}" not in text, (node, line)
            last = 0
            for frame, name, weight in keys:
                assert frame > last and 0 < weight <= 1, (node, line)
                last = frame
                used.add(name)
            voice = f"VO_wyatt_{node}_{line}"
            if voice in speech:
                scored.add(voice)
                latest = round(speech[voice]["seconds"] * 30)
                looks = attention["looks"].get(node, {}).get(line, [])
                assert last <= latest and (not looks or looks[-1][0] <= latest), (voice, latest)
            tracks[line] = timed_keys(keys)
    assert scored == speech.keys(), ("Missing recorded lines", speech.keys() - scored)
    library = {"Rest": REST, **POSES, **ACCENTS}
    expected = POSES.keys() | ACCENTS.keys() | RESTS.keys()
    assert used - {"Rest"} == expected, (used - {"Rest"}).symmetric_difference(expected)
    assert TRAVEL.keys() <= library.keys() | RESTS.keys()
    assert VIA.keys() <= library.keys() and set(VIA.values()) == GUIDES.keys()
    library.update(GUIDES)
    library.update(RESTS)

    assert RIGHT_LEAD.keys() <= POSES.keys() and all(abs(v) <= 0.2 for v in RIGHT_LEAD.values())
    targets = attention["targets"]
    for target in targets.values():
        assert (
            target in parent if isinstance(target, str) else len(target) == 3 and all(map(isfinite, target))
        ), target
    for node, tracks in attention["looks"].items():
        for line, keys in tracks.items():
            assert line in lines[node], (node, line)
            last = 0
            assert keys, (node, line)
            if script[node].get("choices") and int(line) + 1 == len(script[node]["lines"]):
                assert keys[-1][1] == "Player", (node, line, "choice should return to camera")
            for frame, name in keys:
                assert frame > last and (name in targets or name == "Player"), (node, line, name)
                last = frame
    data = {}
    for name, spec in library.items():
        local, _ = solve(spec)
        rotations = {}
        for n in parent:
            delta = local[n].to_quaternion() @ IDLE[n].to_quaternion().inverted()
            if delta.to_exponential_map().length < 0.0001:
                continue
            assert n.startswith(
                (
                    "spine_",
                    "neck_",
                    "head",
                    "clavicle_",
                    "upperarm_",
                    "lowerarm_",
                    "hand_",
                    "thumb_",
                    "index_",
                    "middle_",
                    "ring_",
                    "pinky_",
                )
            ), n
            q = (flip @ delta.to_matrix().to_4x4() @ flip).to_quaternion()
            rotations[n] = [round(x, 7) for x in (q.x, q.y, q.z, q.w)]
        data[name] = rotations
    bones = [n for n in parent if any(n in row for row in data.values())]
    values = {k: [x for n in bones for x in row.get(n, (0, 0, 0, 1))] for k, row in data.items()}
    reference = [round(x, 8) for n in bones for x in src["frames"][0][n][1]]
    DEST.mkdir(exist_ok=True)

    def rows(d):
        return ",\n".join(
            "    " + json.dumps(k) + ": " + json.dumps(v, separators=(",", ":")) for k, v in d.items()
        )

    (DEST / "wyatt.json").write_text(
        '{\n  "bones": '
        + json.dumps(bones)
        + ',\n  "poses": {\n'
        + rows(values)
        + '\n  },\n  "lines": {\n'
        + rows(lines)
        + '\n  },\n  "rests": '
        + json.dumps(["Rest", *RESTS])
        + ',\n  "reference": '
        + json.dumps(reference, separators=(",", ":"))
        + ',\n  "via": '
        + json.dumps(VIA)
        + ',\n  "leads": '
        + json.dumps(RIGHT_LEAD)
        + ',\n  "targets": {\n'
        + rows(targets)
        + '\n  },\n  "looks": {\n'
        + rows(attention["looks"])
        + "\n  }\n}\n"
    )
    print(len(bones), "joints", len(values), "poses", sum(map(len, lines.values())), "lines")


def make_action():
    scene = bpy.context.scene
    scene.timeline_markers.clear()
    scene.render.fps = 30
    scene.render.fps_base = 1
    arm.animation_data_clear()
    for bone in arm.pose.bones:
        bone.rotation_mode = "QUATERNION"
    for i, (name, spec) in enumerate({"Rest": REST, **POSES, **ACCENTS, **GUIDES, **RESTS}.items()):
        frame = 1 + i * 10
        scene.timeline_markers.new(name, frame=frame)
        apply_pose(solve(spec)[1], frame)
    action = arm.animation_data.action
    action.name = "Wyatt | Dialogue pose studies"
    # This is an inspection library. Arbitrary adjacent poses are not a clip.
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = "CONSTANT"
    scene.frame_start = 1
    scene.frame_end = frame
    scene.frame_set(21)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Acting.blend"), copy=True)


if __name__ == "__main__":
    export()
    if "--action" in sys.argv:
        make_action()
