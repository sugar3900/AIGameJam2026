"""Apply the Blender solve to an independent copy of the existing dialogue idle."""

import json
from pathlib import Path

import unreal as u

folder = "/Game/ICanFixHim/Characters/FaultyWiring/Studio/"
root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "SourceArt/Generated/Wyatt"
src = json.loads((root / "idle.json").read_text())
name = "QuietPush" if "-quietpush" in u.SystemLibrary.get_command_line().lower().split() else "PushGlasses"
tracks = json.loads((root / f"{name}.json").read_text())
assets = u.EditorAssetLibrary
idle = assets.load_asset(folder + "A_Wyatt_Dialogue")
target = folder + "A_Wyatt_" + name
clip = (
    assets.load_asset(target)
    if assets.does_asset_exist(target)
    else assets.duplicate_loaded_asset(idle, target)
)
assert clip and u.AnimationLibrary.get_num_keys(clip) == len(src["frames"])
for name, keys in tracks.items():
    positions = [u.Vector(*frame[name][0]) for frame in src["frames"]]
    scales = [u.Vector(*frame[name][2]) for frame in src["frames"]]
    rotations = [u.Quat(*key) for key in keys]
    assert clip.controller.set_bone_track_keys(name, positions, rotations, scales, False), name
assert assets.save_loaded_asset(clip, False)
u.log(f"WY {target} updated {len(tracks)} tracks")
