"""Bake the neck and head alignment for Wyatt. Always sample the original idle."""

import unreal as u

assets = u.EditorAssetLibrary
folder = "/Game/ICanFixHim/Characters/FaultyWiring"
source = assets.load_asset(folder + "/A_FaultyWiring_Idle")
path = folder + "/Studio/A_Wyatt_Dialogue"
poses = u.AnimPoseExtensions
options = u.AnimPoseEvaluationOptions()
frames = u.AnimationLibrary.get_num_keys(source)
# In mesh space Wyatt faces +Y. His original idle looks down 9–14 degrees and
# turns about 6 degrees off axis. Retain the breathing, head tilt and sway.
adjustments = {
    "neck_02": u.Rotator(roll=-3.5, pitch=0, yaw=-2).quaternion(),
    "head": u.Rotator(roll=-7, pitch=0, yaw=-3.5).quaternion(),
}
tracks = {name: ([], [], []) for name in adjustments}
for frame in range(frames):
    pose = poses.get_anim_pose_at_frame(source, frame, options)
    for name, adjustment in adjustments.items():
        local = poses.get_bone_pose(pose, name, u.AnimPoseSpaces.LOCAL)
        world = poses.get_bone_pose(pose, name, u.AnimPoseSpaces.WORLD)
        parent = world.rotation * local.rotation.inversed()
        position, rotation, scale = tracks[name]
        position.append(local.translation)
        rotation.append(parent.inversed() * adjustment * world.rotation)
        scale.append(local.scale3d)

idle = assets.load_asset(path) if assets.does_asset_exist(path) else assets.duplicate_loaded_asset(source, path)
assert idle and u.AnimationLibrary.get_num_keys(idle) == frames
for name, keys in tracks.items():
    if not idle.controller.set_bone_track_keys(name, *keys, False):
        raise RuntimeError(f"Cannot update {name}")
if not assets.save_loaded_asset(idle, False):
    raise RuntimeError("Cannot save Wyatt dialogue idle")
u.log(f"WY saved {frames} keys in {path}")
