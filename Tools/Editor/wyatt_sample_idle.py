"""Sample the corrected Unreal idle in local space for the Blender hand solve."""

import json
from pathlib import Path

import unreal as u


def transform(value):
    return [
        value.translation.to_tuple(),
        value.rotation.to_tuple(),
        value.scale3d.to_tuple(),
    ]


root = (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
    / "SourceArt/Generated/Wyatt"
)
root.mkdir(parents=True, exist_ok=True)
folder = "/Game/ICanFixHim/Characters/FaultyWiring/Studio/"
component = u.new_object(u.SkeletalMeshComponent)
component.set_skeletal_mesh_asset(u.EditorAssetLibrary.load_asset(folder + "SK_Wyatt"))
idle = u.EditorAssetLibrary.load_asset(folder + "A_Wyatt_Dialogue")
poses = u.AnimPoseExtensions
options = u.AnimPoseEvaluationOptions()
names = [str(component.get_bone_name(i)) for i in range(component.get_num_bones())]
data = {
    "parent": {n: str(component.get_parent_bone(n)) for n in names},
    "ref": {
        n: transform(component.get_ref_pose_transform(i)) for i, n in enumerate(names)
    },
    "frames": [],
    "duration": idle.get_play_length(),
}
for i in range(u.AnimationLibrary.get_num_keys(idle)):
    pose = poses.get_anim_pose_at_frame(idle, i, options)
    data["frames"].append(
        {
            n: transform(poses.get_bone_pose(pose, n, u.AnimPoseSpaces.LOCAL))
            for n in names
        }
    )
(root / "idle.json").write_text(json.dumps(data))
