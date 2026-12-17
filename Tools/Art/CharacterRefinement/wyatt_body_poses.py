"""Wyatt's acting choices. Angles in degrees. Blender component space, centimetres.

Directions for a hand are specified as if it were the right one, then reflected
for the left. This lets two arms share a grip without forcing perfect symmetry.
"""

from typing import NamedTuple

XYZ = tuple[float, float, float]


class Hand(NamedTuple):
    wrist: XYZ
    aim: XYZ
    palm: XYZ
    shape: str
    pole: XYZ = (-12, 3, -24)


class Low(NamedTuple):
    """For a free arm, let the elbow hang and rotate from the shoulder."""

    forward: float = 0
    out: float = 0
    bend: float = 0


class Pose(NamedTuple):
    # Both head and chest specify the final difference from the neutral silhouette.
    chest: XYZ
    head: XYZ
    # Elevate and protract each clavicle separately, right then left.
    shoulders: tuple[float, float, float, float]
    right: Hand | Low = Low()
    left: Hand | Low = Low()
    # Lower spine offset. Counter-rotate the upper back to keep the chest angle.
    curve: XYZ = (0, 0, 0)


# High palm, smaller echo and the low, reassuring reach.
stop = Hand((-21, -39, 140), (-0.04, -0.25, 1), (0.25, -1, 0.22), "stop", (-16, 3, -24))
lower = Hand((-20, -35, 128), (0.2, -0.60, 0.9), (0.54, -1, -0.24), "steady", (-15, 3, -24))
shield = Hand((-23, -31, 135), (-0.24, -0.18, 1), (0.42, -1, 0.30), "steady", (-17, 2, -26))
ready = Hand((-20, -25, 116), (0.24, -1, 0.12), (0.63, -0.2, 0.77), "loose")
reach = Hand((-15, -48, 130), (0.32, -1, 0.22), (0.62, 0.02, 0.82), "reach", (-7, 2, -24))
offer = Hand((-18, -42, 126), (0.36, -1, 0.31), (0.39, -0.06, 1), "ask", (-9, 3, -24))
open_right = Hand((-22, -31, 126), (-0.21, -1, 0.38), (0.45, 0.03, 1), "ask", (-10, 1, -24))
open_left = Hand((-23, -29, 124), (-0.16, -1, 0.28), (0.54, 0.05, 1), "cup", (-8, 3, -24))

# One hand makes the point and the other gives it a scale.
cup = Hand((-12, -31, 124), (0.85, -0.72, 0.18), (0.16, 0.01, 1), "cup", (-22, 4, -21))
high = Hand((-18, -33, 138.5), (0.77, -0.40, 0.62), (0.80, -0.37, -0.83), "shape", (-15, 4, -21))
count = Hand((-22, -34, 136), (0.06, -0.27, 1), (0.95, -0.21, -0.36), "point", (-13, 5, -25))
close = Hand((-17, -27, 128), (0.44, -0.31, 0.73), (0.87, 0.52, -0.29), "tuck", (-15, 6, -21))
heart = Hand((-11, -23.5, 128), (0.92, 0.17, 0.45), (-0.16, 1, -0.14), "heart", (-22, 4, -22))
rest = Hand((-11, -22, 113), (0.88, -0.37, 0.05), (0.16, 1, -0.28), "rest", (-19, 2, -20))
study = Hand((-18, -41, 130), (0.25, -0.26, 1), (0.51, 1, 0.07), "study", (-16, 5, -24))
thumb = Hand((-24, -34, 140), (0.68, -0.80, 0.66), (0.88, 0.72, -0.23), "thumb", (-18, 4, -22))
show = Hand((-24, -33, 125), (-0.25, -1, 0.32), (0.33, -0.12, 1), "reach", (-10, 3, -22))
pinch = Hand((-17, -35, 136), (0.9, -0.38, 0.83), (0.28, -0.61, -0.86), "pinch", (-15, 4, -24))

# A posture starts at the waist. Even the quiet poses have a particular weight
# distribution, elbow shape, and shoulder line. Head tilt is independent.
POSES = {
    "Alarm": Pose(
        (-7, -3, -4),
        (18, 2, 6),
        (10, 9, 6, 4),
        ready,
        Hand((-21, -20, 109), (0.28, -1, -0.37), (0.94, 0.16, 0.4), "loose"),
        (4, 3, 1),
    ),
    "Stop": Pose((10, -3, 13), (-2, 1, 1), (6, 18, -3, -4), stop, Low(-4, 3, 3), (4, 4, 4)),
    "Steady": Pose((1, 2, 8), (2, -3, 2), (1, 10, -3, 0), lower, Low(-2, 1, 3), (-2, -1, 3)),
    "Firm": Pose((-6, 2, 5), (-5, 0, 2), (-7, -9, -8, -7), Low(1, 2, 4), Low(0, 1, 6), (4, 1, -3)),
    "Relief": Pose((7, -5, -5), (9, 8, -5), (-8, 8, -10, 2), rest, Low(3, 0, 8), (-5, 6, 4)),
    "Apology": Pose((6, 3, -6), (3, -7, 4), (13, 12, 9, 7), open_right, open_left, (-4, -4, 4)),
    "Explain": Pose((1, 5, 10), (-3, 2, 7), (5, 11, -3, 3), high, cup, (1, -6, -5)),
    "Reason": Pose((-3, 3, 8), (-4, -5, 3), (4, 13, -4, -3), count, Low(12, 3, 23), (1, -2, -4)),
    "Measure": Pose(
        (5, -4, -11),
        (7, -5, -7),
        (-1, 4, 5, 14),
        cup._replace(wrist=(-12, -38, 125)),
        Hand((-17, -31.5, 138.5), (0.81, -0.63, 0.42), (0.42, -0.45, -0.85), "shape", (-20, 2, -22)),
        (-2, 3, 4),
    ),
    "Catch": Pose(
        (-5, -2, -4),
        (8, -8, 8),
        (14, 13, 11, 10),
        close,
        Hand((-16, -26, 126), (0.43, -0.24, 0.72), (0.78, 0.66, -0.19), "tuck", (-12, 4, -23)),
        (-4, 4, 3),
    ),
    "Touched": Pose((-4, 4, 7), (3, 8, 3), (1, 11, -5, 1), heart, Low(8, 2, 16), (2, -4, -3)),
    "Plead": Pose(
        (12, -2, 9),
        (4, -8, 3),
        (6, 15, 11, 10),
        offer,
        Hand((-13, -28, 125), (0.51, -0.23, 0.74), (0.47, 0.92, -0.05), "tuck", (-11, 3, -25)),
        (4, 1, 3),
    ),
    "Hands": Pose(
        (3, -2, 3),
        (17, -4, -10),
        (4, 10, 1, 7),
        study,
        Hand((-16, -38, 128), (0.31, -0.26, 0.96), (0.37, 1, -0.11), "study", (-16, 4, -23)),
        (-5, 4, 2),
    ),
    "Wonder": Pose(
        (2, 4, -5),
        (19, 5, 15),
        (-2, 4, 4, 13),
        Hand((-12, -27, 118), (0.83, -0.46, 0.30), (0.25, 1, -0.1), "loose", (-22, 4, -18)),
        Hand((-16, -40, 131), (0.36, -0.26, 1), (0.58, 1, 0), "study", (-16, 2, -24)),
        (-3, -3, 4),
    ),
    "Laugh": Pose(
        (-10, 5, -8),
        (-15, 11, 7),
        (3, 4, 9, 10),
        rest,
        Hand((-13, -27, 127), (0.89, -0.22, 0.37), (0.07, 0.98, -0.1), "float", (-16, 5, -23)),
        (6, -7, 6),
    ),
    "Thumb": Pose((-3, 6, 12), (-1, 10, 3), (7, 12, -4, -3), thumb, Low(4, 0, 12), (3, -4, 0)),
    "Defend": Pose(
        (-8, -3, 5),
        (2, -6, 4),
        (11, 9, 7, 6),
        shield,
        Hand((-17, -29, 130), (0.35, -0.32, 0.95), (0.49, -1, -0.08), "steady", (-13, 2, -22)),
        (-3, 4, -4),
    ),
    "Present": Pose((1, 5, -16), (-2, 3, 6), (-3, -9, 4, 15), Low(5, 3, 13), show, (1, -2, 9)),
    "Offer": Pose((8, -4, 15), (1, 5, 4), (2, 16, -4, -7), reach, Low(0, 4, 4), (5, 6, -3)),
    "PullBack": Pose(
        (-10, -8, -7),
        (1, -10, -7),
        (6, 10, 15, -2),
        Hand((-17, -29, 130), (0.68, -0.28, 0.69), (0.78, 0.18, -0.55), "shape"),
        Hand((-20, -29, 119), (0.59, -0.88, -0.16), (0.51, 0.33, -0.94), "loose", (-10, 6, -26)),
        (3, 4, 6),
    ),
    "Listen": Pose((7, -5, 5), (1, -12, 8), (-4, -1, 0, 4), Low(8, 1, 16), Low(4, 1, 11), (1, 5, -3)),
    "Dip": Pose((6, -2, 0), (15, -3, -2), (-6, 4, -5, 5), Low(1, 1, 6), Low(3, 1, 8), (-5, 2, 1)),
    "Shrink": Pose(
        (12, -2, -4), (13, 3, -5), (21, 18, 19, 16), Low(10, -4, 21), Low(12, -3, 22), (-11, 1, 2)
    ),
    "Bright": Pose((-7, 1, -4), (-7, 4, 6), (-1, -8, 1, -7), Low(11, 6, 25), Low(12, 4, 27), (7, -1, 4)),
    "Breathe": Pose((-10, 0, 2), (-13, -2, -4), (7, -3, 6, -6), Low(1, 1, 3), Low(0, 1, 1), (4, 3, -2)),
    "Read": Pose((12, -7, -7), (18, -5, -12), (-1, 6, 2, 9), Low(-1, 2, 9), Low(0, 0, 10), (3, -4, 1)),
    "Turn": Pose((1, 1, 9), (0, -2, 31), (2, 4, -3, -4), Low(5, 1, 5), Low(1, 3, 4), (-2, -3, -5)),
    "Still": Pose((-5, -2, -5), (3, 0, -4), (4, 3, 3, 1), Low(6, 1, 13), Low(7, 1, 15), (-4, 2, 1)),
    "Confide": Pose((10, 7, -10), (1, 10, 3), (0, 3, 3, 12), Low(11, 3, 24), Low(13, 2, 30), (3, -2, 3)),
    "Flinch": Pose(
        (-9, -8, -8),
        (8, -8, 17),
        (7, 8, 19, 7),
        Hand((-18, -23, 116), (0.37, -1, 0.31), (0.75, 0.05, -0.62), "loose"),
        Hand((-18, -26, 123), (0.62, -0.79, 0.11), (0.45, 0.35, -1), "shape", (-24, 3, -20)),
        (-3, 6, 1),
    ),
    "Shy": Pose(
        (4, -4, -10),
        (9, -9, 12),
        (5, 10, 9, 6),
        Hand((5, -22.46, 117), (0.95, 0.05, -0.33), (0.25, 0.98, 0.05), "float", (-22, 2, -18)),
        Hand((-21, -19.5, 103), (0.33, -0.44, -0.86), (0.73, 0.52, 0.11), "hang", (-15, 8, -25)),
        (-7, 5, 6),
    ),
    "Lean": Pose((13, -7, -5), (-1, -11, 6), (-6, 0, -1, 9), Low(0, 4, 10), Low(10, 2, 27), (6, 3, 2)),
    "Handoff": Pose(
        (10, -3, 4),
        (26, -3, 1),
        (3, 10, 0, 8),
        pinch,
        Hand((-10, -33, 122), (0.91, -0.52, 0.13), (0.33, 0.21, 0.94), "cup", (-22, 2, -19)),
        (1, 2, -4),
    ),
    # Keep opposite index pads together. In this grip the contact is at
    # vertices 51 and 11253, not the centres of the distal phalanges.
    "Fidget": Pose(
        (4, -2, -5),
        (6, -6, -6),
        (7, 12, 4, 9),
        Hand((-16.286, -26.281, 122.941), (0.89, -0.48, 0.20), (0.35, 0.95, -0.38), "fold", (-8, 6, -27)),
        Hand((-14.923, -27.58, 122.895), (0.87, -0.52, 0.27), (0.4, 0.94, -0.05), "fold", (-8, 6, -27)),
        (-4, 4, 0),
    ),
}


class Grip(NamedTuple):
    # Index through little finger. Each row gives MCP, PIP, DIP curl and fan.
    fingers: tuple[tuple[float, float, float, float], ...]
    # Each thumb segment has its own direction in the hand plane and opposition
    # towards the palm. The base of the thumb has much less freedom than its tip.
    thumb: tuple[tuple[float, float], ...]
    arch: float = 0


GRIPS = {
    "stop": Grip(
        ((1, -3, 0, 8), (2, -4, 1, 2), (5, 0, 0, -3), (9, 5, 1, -9)), ((42, 16), (51, 12), (47, 15)), 1
    ),
    "steady": Grip(
        ((5, 6, 3, 5), (6, 5, 1, 1), (11, 10, 4, -3), (17, 14, 6, -7)), ((39, 19), (48, 15), (43, 17)), 1.5
    ),
    "loose": Grip(
        ((13, 17, 8, 4), (21, 19, 9, 2), (24, 25, 12, 1), (31, 30, 11, -2)), ((31, 26), (32, 30), (21, 33)), 4
    ),
    "reach": Grip(
        ((7, 9, 3, 4), (9, 10, 5, 1), (13, 17, 7, -1), (22, 22, 9, -5)), ((37, 22), (41, 24), (34, 31)), 3
    ),
    "ask": Grip(
        ((4, 6, 3, 9), (8, 9, 4, 2), (13, 13, 8, -3), (21, 17, 9, -7)), ((41, 18), (47, 21), (38, 26)), 2
    ),
    "cup": Grip(
        ((9, 12, 4, 6), (16, 15, 10, 2), (21, 23, 9, -1), (28, 29, 13, -5)), ((36, 26), (42, 30), (29, 37)), 4
    ),
    "shape": Grip(
        ((17, 17, 9, 5), (22, 20, 8, 2), (29, 29, 11, -1), (37, 36, 17, -4)),
        ((33, 29), (27, 41), (15, 47)),
        5,
    ),
    "point": Grip(
        ((2, 1, 2, 4), (53, 72, 40, 4), (56, 74, 37, 3), (59, 70, 37, 1)), ((22, 20), (16, 32), (8, 48)), 4
    ),
    "tuck": Grip(
        ((34, 44, 19, 2), (43, 55, 20, 3), (52, 58, 24, 2), (57, 59, 29, 0)),
        ((30, 26), (25, 36), (11, 44)),
        4,
    ),
    "fold": Grip(
        ((8, 14, 6, 4), (44, 59, 31, 4), (49, 64, 29, 2), (54, 62, 29, 1)),
        ((30, 28), (26, 34), (13, 35)),
        5,
    ),
    "float": Grip(
        ((11, 13, 4, 5), (14, 18, 8, 2), (21, 26, 12, -1), (28, 29, 13, -3)),
        ((31, 20), (35, 24), (26, 28)),
        2,
    ),
    "heart": Grip(
        ((3, 6, 2, 8), (6, 4, 1, 2), (11, 6, 3, -2), (15, 10, 4, -7)), ((38, 14), (44, 13), (40, 13)), 1
    ),
    "rest": Grip(
        ((9, 10, 5, 4), (12, 10, 4, 1), (14, 13, 7, 0), (18, 19, 8, -4)), ((32, 21), (33, 22), (27, 25)), 2
    ),
    "hang": Grip(
        ((6, 6, 3, 3), (10, 10, 6, 1), (14, 15, 5, 0), (20, 17, 8, -2)), ((25, 22), (24, 21), (18, 26)), 2
    ),
    "study": Grip(
        ((12, 11, 5, 6), (17, 13, 7, 2), (24, 20, 10, -1), (32, 22, 13, -5)),
        ((34, 22), (38, 24), (28, 32)),
        3,
    ),
    "thumb": Grip(
        ((62, 81, 42, 1), (64, 78, 39, 4), (65, 79, 40, 3), (59, 76, 38, 3)),
        ((56, 11), (64, 11), (59, 12)),
        3,
    ),
    "pinch": Grip(
        ((18, 59, 31, 6), (44, 66, 32, 2), (52, 67, 36, 0), (55, 63, 32, -2)),
        ((32, 16), (20, 26), (-5, 35)),
        4,
    ),
}

# A neutral fallback for lines without an accent. Keeps the hanging fingers
# clear of the bottom of the coat when the player is looking at the full model.
REST = Pose((0, 0, 0), (0, 0, 0), (0, 0, 0, 0), Low(3, 1, 7), Low(4, 1, 9))

# A rest can carry a thought across a line change. Keep the wrists below the
# speaking space, hands loose and elbows uneven. These stances let the live
# idle move the collar, arms, fingers and neck again. Keep the chin within
# reach of the eyes when the player is choosing a reply.
RESTS = {
    # Slightly forward on the left, listening for a reply.
    "RestAttentive": Pose((5, -4, 7), (0, -7, 4), (-4, 1, 1, 6), Low(8, 1, 18), Low(3, -1, 6), (3, 6, -2)),
    # Tucked chin and one lifted shoulder, as if he might take it back.
    "RestShy": Pose((7, -2, -9), (6, -4, 6), (5, 12, 14, 8), Low(8, -2, 30), Low(9, -1, 13), (-6, 3, 2)),
    # Draw one side away and keep the eyes on the listener.
    "RestGuarded": Pose((-4, 3, 14), (2, 3, 5), (8, 9, -1, -5), Low(12, -1, 22), Low(3, 4, 7), (-3, -5, -4)),
    # The elbows hang heavy. The stoop comes from the ribs, not a nod.
    "RestHeavy": Pose((10, 3, -4), (7, 4, -1), (-8, 6, -9, 3), Low(-2, 0, 3), Low(1, 1, 5), (-8, -5, 2)),
    # He has made his decision. Shoulders low and square, chin level.
    "RestSteady": Pose((-3, 1, 3), (-2, 0, 1), (-6, -5, -6, -5), Low(1, 2, 5), Low(2, 1, 8), (2, 0, -2)),
    # Comfortable enough to close a little of the distance.
    "RestWarm": Pose((5, 5, -8), (0, 8, -2), (-3, 1, 2, 7), Low(4, 1, 6), Low(9, -2, 27), (1, -5, 1)),
    # Shoulders open after the repair. Keep a little weight off centre.
    "RestEasy": Pose((-5, -4, -7), (-3, -4, 3), (-6, -5, -3, -6), Low(10, 0, 20), Low(2, 2, 4), (4, 5, 1)),
}
# His shoulder is still up from the fire, but he meets the player's eyes.
RESTS["RestCaught"] = RESTS["RestShy"]._replace(head=(0, 4, 11))

# Fraction of the transition by which the right arm leads at its midpoint.
# Negative means left first. In Shy, clear the left sleeve before reaching across.
RIGHT_LEAD = {
    "Shy": -0.085,
    "Fidget": -0.04,
    "Offer": 0.068,
    "PullBack": 0.079,
    "Measure": -0.02,
    "Explain": -0.037,
    "Plead": -0.054,
    "Hands": 0.060,
    "Wonder": -0.055,
    "Laugh": 0.043,
    "Apology": 0.036,
    "Present": -0.042,
    "Defend": 0.055,
    "Handoff": -0.025,
    "Flinch": -0.051,
}

# Secondary shapes for the in-betweens. A breath should move the ribs while a
# hand keeps its contact. Scaling a whole key toward idle would drop both arms.
ACCENTS = {
    # Quieter changes in thought. Keep the hands low through the newspaper
    # and let the turning point come from his eyes, breath and jaw line.
    # The eyes only have 12 degrees sideways and 8 vertically. Help a
    # sustained look with the neck and raise the detail into his eyeline.
    # Retain the same hand targets when he looks back up at the player.
    "WatchReach": POSES["Offer"]._replace(head=(19, 0, -6)),
    "WatchSpark": POSES["PullBack"]._replace(
        chest=(-6, -6, -6),
        head=(20, -6, 1),
        shoulders=(4, 8, 10, 0),
        right=POSES["PullBack"].right._replace(wrist=(-16, -33, 135)),
    ),
    "WatchPoint": POSES["Reason"]._replace(
        head=(7, -4, -13),
        right=count._replace(wrist=(-18, -38, 138)),
    ),
    "Gauge": POSES["Measure"]._replace(head=(24, -2, 12)),
    "WatchTrace": POSES["Explain"]._replace(
        chest=(3, 4, 8),
        head=(19, 2, -5),
        shoulders=(2, 13, -2, 3),
        right=high._replace(wrist=(-15, -37, 139), aim=(0.80, -0.44, 0.39)),
    ),
    "ReadFine": POSES["Dip"]._replace(head=(20, -2, -4)),
    "ReadAcross": POSES["Read"]._replace(
        chest=(11, -6, -5),
        head=(20, -4, -4),
        shoulders=(-2, 6, 1, 8),
    ),
    "Remember": POSES["Dip"]._replace(
        chest=(3, -1, -2),
        head=(9, -4, -5),
        shoulders=(-3, 3, -2, 4),
    ),
    "HoldBreath": POSES["Still"]._replace(
        chest=(-6, -1, -4),
        head=(1, -2, -4),
        shoulders=(7, 4, 6, 3),
    ),
    "Nod": POSES["Firm"]._replace(
        chest=(-4, 1, 4),
        head=(4, 1, 2),
        shoulders=(-6, -8, -7, -6),
    ),
    "Brace": POSES["Alarm"]._replace(
        chest=(-4, -4, 2),
        head=(17, 1, 6),
        shoulders=(12, 12, 5, 1),
        right=ready._replace(wrist=(-20, -30, 122), aim=(0.16, -0.91, 0.63), palm=(0.92, -0.36, 0.16)),
        left=Low(11, 5, 20),
    ),
    "StopHold": POSES["Stop"]._replace(
        chest=(8, -3, 11),
        head=(1, -1, 2),
        shoulders=(4, 17, -4, -3),
        right=stop._replace(wrist=(-21, -38, 139), aim=(-0.01, -0.28, 1)),
    ),
    "SteadySoft": POSES["Steady"]._replace(
        chest=(3, 2, 7),
        head=(6, -4, 2),
        shoulders=(0, 8, -2, 1),
        right=lower._replace(wrist=(-20, -34, 126), aim=(0.17, -0.65, 0.81)),
    ),
    "Exhale": POSES["Relief"]._replace(
        chest=(3, -4, -3),
        head=(3, 5, -4),
        shoulders=(-3, 8, -4, 3),
        right=rest._replace(wrist=(-12, -24, 116)),
    ),
    "Tremble": POSES["Breathe"]._replace(
        chest=(-9.2, -0.6, 2.1),
        head=(-12.6, -1.5, -4.3),
        shoulders=(9, -1.5, 7, -4),
    ),
    "Steeling": POSES["Firm"]._replace(
        chest=(-2, 1, 3),
        head=(3, -1, 1),
        shoulders=(-1, -4, -2, -1),
    ),
    "ApologySoft": POSES["Apology"]._replace(
        chest=(4, 2, -3),
        head=(6, -4, 1),
        shoulders=(7, 8, 4, 5),
        right=open_right._replace(wrist=(-22, -30, 122), aim=(-0.11, -1, 0.29)),
        left=open_left._replace(wrist=(-23, -27, 119), aim=(-0.13, -1, 0.14)),
    ),
    "Trace": POSES["Explain"]._replace(
        chest=(3, 4, 8),
        head=(4, 2, 4),
        shoulders=(2, 13, -2, 3),
        right=high._replace(wrist=(-16, -34, 136.5), aim=(0.80, -0.44, 0.39)),
    ),
    "PointBeat": POSES["Reason"]._replace(
        chest=(1, 2, 10),
        head=(1, -4, 4),
        shoulders=(3, 14, -4, -2),
        right=count._replace(wrist=(-21, -37, 134), aim=(0.08, -0.39, 0.93)),
    ),
    # Compensate for shoulder-to-wrist follow-through in the middle
    # of the roll as well as aligning the two stationary endpoints.
    "FidgetRoll": POSES["Fidget"]._replace(
        chest=(3, -0.5, -3.75),
        head=(9, -7, -7),
        shoulders=(7, 11, 6, 10),
        right=POSES["Fidget"].right._replace(wrist=(-15.679, -25.444, 123.376), aim=(0.87, -0.46, 0.152)),
        left=POSES["Fidget"].left._replace(wrist=(-15.567, -26.991, 122.636), aim=(0.88, -0.56, 0.295)),
    ),
    "PleadSoft": POSES["Plead"]._replace(
        chest=(8, -1, 6),
        head=(1, -5, 3),
        shoulders=(3, 14, 6, 10),
        right=offer._replace(wrist=(-19, -38, 124), aim=(0.43, -1, 0.21)),
        left=POSES["Plead"].left._replace(wrist=(-13, -27, 124)),
    ),
    "LookCloser": POSES["Hands"]._replace(
        chest=(4, -3, 5),
        head=(18, -5, -13),
        shoulders=(7, 13, 0, 6),
        right=study._replace(wrist=(-17, -39, 133), aim=(0.24, -0.11, 1), palm=(0.26, 1, 0.01)),
        left=POSES["Hands"].left._replace(wrist=(-17, -37, 125)),
    ),
    "LookUp": POSES["Wonder"]._replace(
        chest=(0, 3, -4),
        head=(1, 4, 4),
        shoulders=(-3, 4, 0, 11),
        left=POSES["Wonder"].left._replace(wrist=(-17, -39, 128), aim=(0.28, -0.38, 0.91)),
    ),
    "LaughOut": POSES["Laugh"]._replace(
        chest=(-3, 5, -6),
        head=(-6, 9, 5),
        shoulders=(7, 7, 12, 12),
        right=rest._replace(wrist=(-11, -23, 114)),
        left=POSES["Laugh"].left._replace(wrist=(-14, -27, 129)),
    ),
    "LaughIn": POSES["Laugh"]._replace(
        chest=(-8, 4, -7),
        head=(-12, 10, 5),
        shoulders=(2, 4, 7, 8),
        left=POSES["Laugh"].left._replace(wrist=(-13, -27, 126)),
    ),
    "ThumbPrep": POSES["Thumb"]._replace(
        chest=(1, 3, 6),
        head=(4, 6, 1),
        shoulders=(4, 10, -2, -1),
        right=thumb._replace(wrist=(-23, -30, 126), aim=(0.59, -0.85, 0.42), shape="tuck"),
    ),
    "ThumbHold": POSES["Thumb"]._replace(
        chest=(-2, 5, 10),
        head=(1, 8, 2),
        shoulders=(5, 10, -5, -2),
        right=thumb._replace(wrist=(-24, -33, 138)),
    ),
    "PullBackHold": POSES["PullBack"]._replace(
        chest=(-6, -6, -6),
        head=(5, -7, -8),
        shoulders=(4, 8, 10, 0),
        right=POSES["PullBack"].right._replace(wrist=(-17, -29, 128)),
    ),
    # The player's hand catches him. Recoil through one shoulder and the
    # ribs, leaving his offered wrist at the point the player is holding.
    "FirstTouch": POSES["Offer"]._replace(
        chest=(-2, -6, 6),
        head=(10, -5, 1),
        shoulders=(10, 15, 9, 3),
        left=Low(8, 2, 14),
        curve=(2, 5, 1),
    ),
    # The memory of the wire. He finds the hand that held it, with the
    # fingers half curled. Keep the other arm hanging under its own weight.
    "RecallHand": Pose(
        (6, -2, 3),
        (22, -4, -8),
        (0, 9, -5, 3),
        Hand((-15, -36, 126), (0.44, -0.68, 0.64), (0.54, 0.74, 0.43), "loose", (-18, 4, -25)),
        Low(1, 0, 5),
        (-4, 2, -1),
    ),
    # Indicate the work in front of him, below and to his left. The high
    # counting finger belongs to the earlier explanation of the problem.
    "DirectRepair": Pose(
        (4, -3, 13),
        (11, -1, 9),
        (3, 12, -5, -3),
        Hand((-12, -41, 128), (0.69, -0.68, -0.27), (0.55, 0.12, -0.92), "point", (-18, 4, -23)),
        Low(6, 2, 9),
        (1, 2, 1),
    ),
}

# Guide the forearms around each other on the way to and from close contact.
# Only used during travel. Keep the fingertips together during the small roll.
VIA = {"Fidget": "OpenHands", "FidgetRoll": "OpenHands", "Shy": "OverSleeve"}
GUIDES = {
    "OpenHands": POSES["Fidget"]._replace(
        right=POSES["Fidget"].right._replace(wrist=(-23, -29, 126)),
        left=POSES["Fidget"].left._replace(wrist=(-22, -27, 125)),
    ),
    "OverSleeve": POSES["Shy"]._replace(
        right=POSES["Shy"].right._replace(wrist=(-14, -30, 119), aim=(0.92, -0.1, -0.24)),
        # Allow the released sleeve to swing clear even at the far end
        # of the idle weight shift, when the coat tails are closest.
        left=POSES["Shy"].left._replace(wrist=(-29, -25, 104), aim=(0.18, -0.48, -0.87)),
    ),
}
