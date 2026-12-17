"""Shared geometry for Blender contact tests and all three game LODs."""

from mathutils import Matrix, Vector


def slipped(point):
    # Rotate about the ears and travel forward along the bridge of the nose.
    pivot = Vector((0, 2.4, 163.5))
    return pivot + Matrix.Rotation(0.115, 3, "X") @ (point - pivot) + Vector((0, -0.88, 0))


def controls(ob):
    if ob.name == "Glasses":
        ob.shape_key_add(name="Basis", from_mix=False)
        key = ob.shape_key_add(name="GlassesSlip", from_mix=False)
        for point in key.data:
            point.co = slipped(point.co)
    elif ob.name == "Wyatt • Hair":
        from wyatt_static import lift_curls

        lift_curls(ob)
