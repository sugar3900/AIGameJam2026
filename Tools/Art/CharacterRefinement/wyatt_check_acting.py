"""Sweep Wyatt's exported dialogue gestures for arm, hand and coat intersections.

Run in Blender on Wyatt.blend after wyatt_acting.py. Pass -- --skips to also
interrupt the movements at three phases, delay voice onset, check grip releases
across the idle and cancel both glasses clips. Pass -- --encounters for just
the four encounter fades, early advances and dialogue exits. Test the bridge
contact in game.
"""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wyatt_acting import DEST
from wyatt_gesture import solve as solve_glasses
from wyatt_rig import M, Q, V, parent, ref, src


def region(bone):
    prefix = bone.split("_")[0]
    if prefix in {"thumb", "index", "middle", "ring", "pinky", "hand"}:
        return bone[-1]
    if prefix in {"lowerarm", "upperarm"}:
        return prefix + bone[-1]
    if prefix in {"head", "neck", "clavicle", "spine", "pelvis", "thigh"}:
        return "coat"
    return "other"


class Skin:
    """Use the existing artist weights. Partition faces once, then refit each sample."""

    def __init__(self):
        obj = bpy.data.objects["Wyatt"]
        mesh = obj.data
        self.count = len(mesh.vertices)
        groups = defaultdict(list)
        labels = []
        for v in mesh.vertices:
            weights = [
                (g.weight, obj.vertex_groups[g.group].name)
                for g in v.groups
                if g.weight > 0 and obj.vertex_groups[g.group].name in parent
            ]
            total = sum(weight for weight, bone in weights)
            labels.append(region(max(weights)[1]))
            for weight, bone in weights:
                groups[bone].append([v.index, *v.co, 1, weight / total])
        self.weights = []
        for bone, entries in groups.items():
            rows = np.asarray(entries)
            self.weights.append(
                (
                    bone,
                    rows[:, 0].astype(int),
                    (rows[:, 1:5] * rows[:, 5:6]) @ np.asarray(ref[bone].inverted()).T,
                )
            )

        faces = defaultdict(list)
        mesh.calc_loop_triangles()
        for triangle in mesh.loop_triangles:
            indices = tuple(triangle.vertices)
            part = Counter(labels[i] for i in indices).most_common(1)[0][0]
            faces[part].append(indices)
        self.parts = {}
        for part, triangles in faces.items():
            indices, local = np.unique(np.asarray(triangles), return_inverse=True)
            self.parts[part] = (indices, local.reshape(-1, 3).tolist(), triangles)

    def vertices(self, world):
        vertices = np.zeros((self.count, 3))
        for bone, indices, points in self.weights:
            vertices[indices] += points @ np.asarray(world[bone])[:3].T
        return vertices

    def collisions(self, world):
        vertices = self.vertices(world)
        boxes = {}
        trees = {}

        def box(name):
            if name not in boxes:
                v = vertices[self.parts[name][0]]
                boxes[name] = v.min(axis=0), v.max(axis=0)
            return boxes[name]

        def tree(name):
            if name not in trees:
                indices, triangles, _ = self.parts[name]
                trees[name] = BVHTree.FromPolygons(vertices[indices].tolist(), triangles, all_triangles=True)
            return trees[name]

        # Exclude the seam on the same wrist and the creases of individual hands.
        for side, other in (("r", "l"), ("l", "r")):
            for first, second in (
                (side, "coat"),
                ("lowerarm" + side, "coat"),
                (side, "lowerarm" + other),
                (side, "upperarm" + other),
                (side, other),
            ):
                if first == "l" and second == "r":
                    continue
                lo, hi = box(first)
                low, high = box(second)
                if (lo > high).any() or (low > hi).any():
                    continue
                for i, j in tree(first).overlap(tree(second)):
                    if set(self.parts[first][2][i]).isdisjoint(self.parts[second][2][j]):
                        yield first + "/" + second
                        break


class Interrupted(NamedTuple):
    start: tuple
    keys: tuple
    frame: float


def transitions(data, nodes, skips=False):
    """Continuous tracks, including the overlap between consecutive movements."""
    paths = {}

    def keys(n, i):
        if any(tag in nodes[n]["lines"][i] for tag in ("{gesture:PushGlasses}", "{gesture:QuietPush}")):
            # The rest under the clip matches the stance at either end.
            return ((30, "Rest", 1),)
        return tuple(map(tuple, data["lines"].get(n, {}).get(str(i), [[33, "Rest", 1]])))

    def add(source, start, marks, exits=()):
        paths.setdefault((start, marks), source)
        if not skips:
            return
        previous = 0
        pose = start
        for frame, name, amount in marks:
            end = name, amount
            if pose != end:
                for dest, next_key in exits:
                    for phase in (0.33, 0.65, 1.0):
                        at = previous + phase * (frame - previous)
                        # On the key itself, the wrist can still be catching up.
                        takeoff = Interrupted(start, marks, at)
                        paths.setdefault((takeoff, (next_key,)), f"{source} at {at:.1f} to {dest}")
                    paths.setdefault((end, (next_key,)), f"{source} held at {frame} to {dest}")
            previous = frame
            pose = end

    # Include choices, topics and the return to a held line. A topic resumes
    # the last key even if the player clicked through an earlier accent.
    outgoing = defaultdict(list)
    arrivals = defaultdict(set)
    for node, scene in nodes.items():
        for i, line in enumerate(scene["lines"]):
            marks = keys(node, i)
            outgoing_line = outgoing[node, i]
            if i + 1 < len(scene["lines"]):
                outgoing_line.append((f"{node}.{i + 1}", keys(node, i + 1)[0]))
            else:
                links = [c.get("goto") for c in scene.get("choices", [])] + [scene.get("goto")]
                for dest in links:
                    if dest:
                        outgoing_line.append((dest, keys(dest, 0)[0]))
                        arrivals[dest].add(marks[-1][1:])
            for topic, option in scene.get("topics", {}).items():
                if "|" + topic + "]" not in line and "[" + topic + "]" not in line:
                    continue
                dest = option["goto"]
                outgoing_line.append((dest, keys(dest, 0)[0]))
                hold = marks[-1][1:]
                arrivals[dest].add(hold)
                outgoing[dest, len(nodes[dest]["lines"]) - 1].append((f"resume {node}.{i}", (29, *hold)))

    for node, scene in nodes.items():
        starts = sorted({("Rest", 1), *arrivals[node]})
        for i in range(len(scene["lines"])):
            marks = keys(node, i)
            exits = outgoing[node, i]
            for start in starts:
                add(f"{node}.{i}", start, marks, exits)
            held = marks[-1][1:]
            for dest, first in exits:
                paths.setdefault((held, (first,)), f"{node}.{i} to {dest}")
            starts = [held]

    for name in data["poses"]:
        if name not in data["via"].values():
            add("from rest", ("Rest", 1), ((33, name, 1),))
            add("to rest", (name, 1), ((33, "Rest", 1),))
    return paths


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def rotation(x, y, z, w):
    # Convert Unreal's local axes to Blender.
    return Q((w, -x, y, -z)).normalized()


class State(NamedTuple):
    offset: dict
    guide: str | None
    lock: float
    guide_weight: float = 1


class Playback:
    """Reproduce FDialogueActing and the animation proxy on the source skeleton."""

    def __init__(self, data):
        self.data = data
        bones = data["bones"]

        def unpack(row):
            assert len(row) == 4 * len(bones)
            return {bone: rotation(*row[4 * i : 4 * i + 4]) for i, bone in enumerate(bones)}

        self.poses = {k: unpack(v) for k, v in data["poses"].items()}
        self.reference = unpack(data["reference"])
        self.timing = defaultdict(list)
        self.pin = {}
        for bone in bones:
            side = 1 if bone.endswith("_r") else -1 if bone.endswith("_l") else 0
            part = bone.split("_")[0]
            delay = {
                "spine": 0,
                "neck": 0.9,
                "head": 0.9,
                "clavicle": 0.5,
                "upperarm": 1.2,
                "lowerarm": 2.3,
                "hand": 3.2,
            }.get(part, 4.2)
            self.timing[side, delay + (0.8 if side < 0 else 0)].append(bone)
            self.pin[bone] = 1 if side else 0 if part == "spine" else 0.48

        self.idle = []
        for row in src["frames"]:
            base = {}
            for bone, (t, quat, scale) in row.items():
                base[bone] = (V((t[0], -t[1], t[2])), rotation(*quat))
            self.idle.append(base)

    def world(self, state, tick, clip=None, weight=0):
        base = self.idle[tick % len(self.idle)]
        world = {"None": M.Identity(4)}
        for bone, p in parent.items():
            translation, r = base[bone]
            if bone in state.offset:
                r = state.offset[bone] @ r.slerp(self.reference[bone], self.pin[bone] * state.lock)
            if weight > 0:
                # The Unreal proxy blends the absolute clip over the dialogue pose.
                target = clip[bone].to_quaternion()
                target.make_compatible(r)
                r = (r * (1 - weight) + target * weight).normalized()
                translation = translation.lerp(clip[bone].translation, weight)
            world[bone] = world[p] @ M.LocRotScale(translation, r, None)
        return world

    def pose(self, key):
        if isinstance(key, Interrupted):
            return self.track(key.start, key.keys)(key.frame)
        name, amount = key
        offsets = self.poses[name]
        if amount != 1:
            offsets = {b: self.poses["Rest"][b].slerp(q, amount) for b, q in offsets.items()}
        lock = 0.28 if name in self.data["rests"] else 1
        return State(offsets, self.data["via"].get(name), lock)

    def track(self, start, marks):
        begin = self.pose(start)
        # Allow the same additional lead-in when a click skips preparation.
        duration, name, amount = marks[0]
        if duration < 18:
            end = self.pose((name, amount))
            limit = min(18, marks[1][0] - 4) if len(marks) > 1 else 18
            for arm in ("upperarm_r", "upperarm_l", "lowerarm_r", "lowerarm_l"):
                delta = begin.offset[arm].rotation_difference(end.offset[arm])
                degrees = math.degrees(delta.to_exponential_map().length)
                duration = max(duration, min(limit, degrees / 4.5))
            marks = ((duration, name, amount), *marks[1:])
        follow = min(1, duration / 24)
        keys = [(0, begin, 0)]
        carry = {}
        window = 2
        if isinstance(start, Interrupted) and start.frame > 0:
            # The old path eases into a grip. Never extrapolate through contact.
            if name in self.data["rests"]:
                for at, target, _ in start.keys:
                    if at >= start.frame:
                        if target in self.data["rests"]:
                            window = min(6, max(2, at - start.frame))
                        break
            ahead = self.track(start.start, start.keys)(start.frame + window)
            carry = {b: q.inverted() @ ahead.offset[b] for b, q in begin.offset.items()}
        for frame, name, weight in marks:
            keys.append((frame, self.pose((name, weight)), self.data["leads"].get(name, 0)))

        def segment(at):
            i = 1
            while i + 1 < len(keys) and at >= keys[i][0]:
                i += 1
            first, a, _ = keys[i - 1]
            last, b, lead = keys[i]
            t = max(0, min(1, (at - first) / (last - first)))
            return a, b, t, lead, i == 1

        def sample(frame, elapsed=None):
            before, after, phase, _, _ = segment(frame - 2.5 * follow)
            weight = ease(phase)
            lock = before.lock + (after.lock - before.lock) * weight
            guide = before.guide if phase < 0.5 else after.guide
            # The incoming line inherits only the unused part of the arc.
            if before.guide == after.guide:
                guide_weight = before.guide_weight + (1 - before.guide_weight) * weight
            else:
                guide_weight = (1 - 2 * weight) ** 2 * (before.guide_weight if phase < 0.5 else 1)
            offset = {}
            # A new voice may still be buffering as the outgoing wrist slows down.
            travel = frame if elapsed is None else elapsed
            distance = 1 - max(0, 1 - travel / (3 * window)) ** 3
            for (side, delay), bones in self.timing.items():
                a, b, t, lead, opening = segment(frame - delay * follow)
                alpha = ease(t)
                arc = 4 * alpha * (1 - alpha) * a.guide_weight if a.guide != b.guide and side else 0
                u = ease(t + side * lead * 4 * t * (1 - t))
                for bone in bones:
                    first, last = a.offset[bone], b.offset[bone]
                    if opening and carry and distance > 0:
                        first = (first @ Q().slerp(carry[bone], distance)).normalized()
                    if arc and a.guide:
                        first = first.slerp(self.poses[a.guide][bone], arc)
                    if arc and b.guide:
                        last = last.slerp(self.poses[b.guide][bone], arc)
                    offset[bone] = first.slerp(last, u)
            return State(offset, guide, lock, guide_weight)

        sample.end = math.ceil(keys[-1][0] + 5 * follow)
        sample.carry = math.ceil(3 * window)
        releasing = begin.guide and begin.guide != keys[1][1].guide
        sample.release_end = math.ceil(duration + 5 * follow) if releasing else 0
        return sample


def check_glasses(playback, sweep, quiet):
    """Check entry, release and cancelled gestures at four phases of the breathing cycle."""
    lines = playback.data["lines"]
    overlay = ((30, "Rest", 1),)
    phases = range(0, len(playback.idle), len(playback.idle) // 4)
    if quiet:
        node, follow = "v4_calm", "2"
        start, lead, previous = ("RestWarm", 1), lines["v4_calm"]["0"], ("RestWarm", 1)
        onset, release, end = 16, 92, 111
    else:
        node, follow = "v1_flirt", "1"
        start, lead, previous = ("RestShy", 1), lines["v1"]["4"], ("RestAttentive", 1)
        onset, release, end = 11, 129, 153
    clip = [solve_glasses(f, quiet)[0] for f in range(end + 1)]

    def weight(f):
        return ease(f / onset) - ease((f - release) / (end - release))

    def cancel(at, tick, back, delay):
        # Match FGlassesGesture::BodyFrame. Sample between the authored poses
        # as the reach slows down. Do not move into an unplayed reaction.
        contact = 42 if quiet else 69
        distance = min(4, at, (contact if at < contact else end) - at)
        for step in range(1, 25):
            t = min(1, step / (2 * distance))
            f = at + distance * t * (2 - t)
            i = int(f)
            sample = clip[i]
            if f > i:
                sample = {b: m.lerp(clip[i + 1][b], f - i) for b, m in sample.items()}
            amount = weight(f) * ease(1 - step / 24)
            yield playback.world(back(max(0, step - delay), step), tick + at + step, sample, amount)

    def release_frames(at, tick):
        back = playback.track(Interrupted(start, overlay, at), lines[node][follow])
        # After bridge contact the quiet push finishes the inspection under
        # speech. Test a second advance during that inspection as well.
        if quiet and at >= 42:
            for step in range(1, end - at + 1):
                f = at + step
                yield playback.world(back(max(0, step - 2), step), tick + f, clip[f], weight(f))
            return
        yield from cancel(at, tick, back, 2)

    # The player can choose the flirt with one hand still pressed to the chest.
    entries = [start] + [Interrupted(previous, lead, f) for f in range(7, lead[-1][0], 10)]
    for tick in phases:
        for entry in entries:
            approach = playback.track(entry, overlay)
            sweep(
                f"{node} at idle {tick} entering from {entry}",
                (playback.world(approach(f), tick + f, clip[f], weight(f)) for f in range(1, onset + 1)),
            )
        hold = playback.track(start, overlay)
        sweep(
            f"{node} at idle {tick} releasing",
            (playback.world(hold(f), tick + f, clip[f], weight(f)) for f in range(release, end + 1)),
        )
        for at in range(1, end):
            sweep(f"{node} at idle {tick} interrupted at {at}", release_frames(at, tick))
        if quiet:
            inspection = Interrupted(start, overlay, 42)
            for at in range(45, end):
                begin = Interrupted(inspection, lines[node][follow], at - 44)
                back = playback.track(begin, lines["v4_honest"]["0"])
                sweep(f"Leaving the inspection at idle {tick} frame {at}", cancel(at, tick, back, 0))


def check_encounters(playback, nodes, sweep):
    """All four clip boundaries and early advance through either sleeve contact."""
    from wyatt_scenes import SEQUENCES, sequence

    clips = {name: [frame for frame, _ in sequence(name)] for name in SEQUENCES}
    lines = playback.data["lines"]
    rest = ("Rest", 1)
    watch = lines["v1"]["0"]
    before = playback.track(rest, watch)
    neutral = playback.pose(rest)

    def pat(frame):
        return ease(frame / 9) * ease((92 - frame) / 17)

    def cancel(at, tick):
        start = Interrupted(rest, watch, at)
        next_line = playback.track(start, lines["v1"]["2"])
        for f in range(1, min(16, 93 - at)):
            blend = pat(at + f) * ease(1 - f / 15)
            yield playback.world(next_line(max(0, f - 2), f), tick + at + f, clips["Sleeve"][at + f], blend)

    for phase in range(4):
        tick = len(playback.idle) * phase // 4
        sweep(
            f"Landing at idle {tick}",
            (
                playback.world(neutral, tick + f, clips["Arrive"][f], ease((63 - f) / 15))
                for f in range(48, 64)
            ),
        )
        sweep(
            f"Sleeve at idle {tick}",
            (playback.world(before(f), tick + f, frame, pat(f)) for f, frame in enumerate(clips["Sleeve"])),
        )
        for at in range(1, 92):
            sweep(f"Sleeve at idle {tick} interrupted at {at}", cancel(at, tick))

        # The first wave can start while one hand is gripping the opposite sleeve.
        farewell = lines["v1_end"]
        prior = tuple(farewell["3"][-1][1:])
        for at in range(0, farewell["4"][-1][0] + 10, 3):
            start = Interrupted(prior, farewell["4"], at)
            pose = playback.track(start, farewell["5"])
            sweep(
                f"Fold at idle {tick} leaving at {at}",
                (playback.world(pose(f), tick + f, clips["Depart"][f], ease(f / 16)) for f in range(17)),
            )

        for node, scene in nodes.items():
            if not scene.get("end") and not scene.get("ending"):
                continue
            i = len(scene["lines"]) - 1
            if i < 0 or node in {"after_rf", "after_fs", "after_ff"}:
                continue
            line = scene["lines"][i]
            previous = tuple(lines.get(node, {}).get(str(i - 1), [(0, *rest)])[-1][1:])
            last = lines.get(node, {}).get(str(i), [(33, *rest)])
            pose = playback.track(previous, last)
            name = "Farewell" if scene.get("ending") or node == "after_rs" else "Depart"
            if "{gesture:Farewell}" in line:
                starts = (45 if "{sfx:Kiss}" in line else 0,)
            else:
                starts = (0, last[0][0] // 2, last[-1][0] + 6)
            for at in starts:
                sweep(
                    f"{name} at {node} line frame {at} idle {tick}",
                    (playback.world(pose(at + f), tick + f, clips[name][f], ease(f / 16)) for f in range(17)),
                )


def check_fingertips(mesh, playback):
    """Measure the same two weighted index pads as FFingerSpark, including the roll."""
    pads = (51, 11253)
    obj = bpy.data.objects["Wyatt"]
    for index, target in zip(pads, ((-49.726, -2.154, 80.108), (49.111, -2.418, 80.107)), strict=True):
        if (obj.data.vertices[index].co - V(target)).length > 0.01:
            raise ValueError("Recalibrate FFingerSpark for the revised mesh")
    gaps = []
    for start, end in (("Fidget", "FidgetRoll"), ("FidgetRoll", "Fidget")):
        roll = playback.track((start, 1), [(23, end, 1)])
        for tick in range(len(playback.idle)):
            for frame in (0, 13, roll.end):
                world = playback.world(roll(frame), tick)
                right, left = mesh.vertices(world)[list(pads)]
                gaps.append(np.linalg.norm(right - left))
        for i in range(roll.end * 4 + 1):
            world = playback.world(roll(i / 4), i // 4)
            right, left = mesh.vertices(world)[list(pads)]
            gaps.append(np.linalg.norm(right - left))
            if any(mesh.collisions(world)):
                raise ValueError(f"Hand intersection during {start} to {end} at {i / 4}")
    print(f"Index pad separation on hold and roll: {min(gaps):.3f}–{max(gaps):.3f} cm", flush=True)
    if max(gaps) > 0.15:
        raise ValueError("Index pads drift apart during the spark")


def check(skips=False, encounters=False):
    data = json.loads((DEST / "wyatt.json").read_text())
    nodes = json.loads((DEST.parent / "Dialogue/wyatt.json").read_text())["nodes"]
    mesh = Skin()
    playback = Playback(data)
    failures = samples = 0

    def sweep(route, worlds):
        nonlocal failures, samples
        issues = {}
        for f, world in enumerate(worlds, 1):
            for contact in mesh.collisions(world):
                issues.setdefault(contact, f)
            samples += 1
        if issues:
            failures += 1
            print(route, "first overlap", issues, flush=True)

    if encounters:
        print("Checking encounter blends and interruptions", flush=True)
        check_encounters(playback, nodes, sweep)
        print(f"Sampled {samples} encounter frames. Movements with intersections = {failures}", flush=True)
        if failures:
            raise RuntimeError("Review the indicated trajectories")
        return

    check_fingertips(mesh, playback)
    paths = transitions(data, nodes, skips)
    print(f"Checking {len(paths)} distinct movements and {len(data['rests'])} resting holds", flush=True)
    for name in data["rests"]:
        pose = playback.pose((name, 1))
        sweep(name, (playback.world(pose, tick) for tick in range(len(playback.idle))))

    for name, end in (("PushGlasses", 153), ("QuietPush", 111)):
        sweep(name, (solve_glasses(f, name == "QuietPush")[1] for f in range(end + 1)))

    for index, ((start, marks), route) in enumerate(paths.items(), 1):
        sample = playback.track(start, marks)
        sweep(
            f"{route} {start} -> {marks}",
            (playback.world(sample(f), samples) for f in range(1, sample.end + 1)),
        )
        if index % 250 == 0:
            print(f"{index}/{len(paths)} movements, {samples} frames", flush=True)

    if skips:
        print("Checking delayed speech and glasses transitions", flush=True)
        for (start, marks), route in paths.items():
            if isinstance(start, Interrupted):
                sample = playback.track(start, marks)
                # Two frames of mixer startup. After the carry ends the two
                # paths coincide again at the same dialogue frame.
                sweep(
                    f"{route} with delayed speech",
                    (playback.world(sample(max(0, f - 2), f), samples) for f in range(1, sample.carry + 2)),
                )
        for quiet in (False, True):
            check_glasses(playback, sweep, quiet)

        # Releasing a sleeve can bring the other hand close to the hem.
        # Test the full drop at fixed phases, independent of route ordering.
        print("Checking grip releases through the idle", flush=True)
        for (start, marks), route in paths.items():
            sample = playback.track(start, marks)
            if not sample.release_end:
                continue
            drop = [sample(f) for f in range(1, sample.release_end + 1)]
            for phase in range(8):
                tick = len(playback.idle) * phase // 8
                sweep(
                    f"{route} releasing at idle phase {tick}",
                    (playback.world(state, tick + i) for i, state in enumerate(drop, 1)),
                )

    print(f"Sampled {samples} frames. Movements with intersections = {failures}")
    if failures:
        raise RuntimeError("Review the indicated trajectories")


if __name__ == "__main__":
    check("--skips" in sys.argv, "--encounters" in sys.argv)
