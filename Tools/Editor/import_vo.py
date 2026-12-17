"""
Import the generated voice-over WAVs into /Game/ICanFixHim/Audio/VO/<script>/.

    python3 Tools/run_in_editor.py Tools/Editor/import_vo.py

Set FIXHIM_VO_VOICE=wyatt in the editor process to import only his selected lines and skip orphan removal.
Otherwise re-imports every clip (they're small, so it's quick), and deletes clips whose WAV no longer exists (lines that
were cut or reworded into silence). Source WAVs come from Tools/Audio/generate_vo.py.
"""
import json
import os

import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(ROOT, "Art Source/Audio/VO")
DEST = "/Game/ICanFixHim/Audio/VO"

with open(os.path.join(SRC, "manifest.json"), encoding="utf-8") as f:
    manifest = json.load(f)

eal = unreal.EditorAssetLibrary
tasks = []
inline_voice = set()
wanted = set()
voice = os.environ.get("FIXHIM_VO_VOICE")
for rel, entry in manifest.items():
    if voice and entry["voice"] != voice:
        continue
    script, filename = rel.split("/")
    name = os.path.splitext(filename)[0]
    folder = f"{DEST}/{script}"
    wanted.add(f"{folder}/{name}")
    if entry["voice"] == "wyatt":
        inline_voice.add(f"{folder}/{name}")
    src = os.path.join(SRC, rel)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tasks.append(task)

if voice and not tasks:
    raise RuntimeError(f"No voice files found for {voice}")
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for task in tasks:
    if not task.get_editor_property("imported_object_paths"):
        raise RuntimeError(f"Audio import failed for {task.get_editor_property('filename')}")

# Streaming the 24 kHz reads advances playback percent about 200 ms before
# the samples reach the mixer. Keep each short read inline in its own asset.
# This preserves the project codec and still loads only the line requested.
for path in sorted(inline_voice):
    wave = eal.load_asset(path)
    if wave.get_editor_property("loading_behavior") != unreal.SoundWaveLoadingBehavior.FORCE_INLINE:
        wave.set_editor_property("loading_behavior", unreal.SoundWaveLoadingBehavior.FORCE_INLINE)
        if not eal.save_loaded_asset(wave):
            raise RuntimeError(f"Could not save inline speech settings for {path}")

# Drop clips for lines that were cut or are no longer voiced.
removed = 0
for path in ([] if voice else eal.list_assets(DEST, recursive=True, include_folder=False)):
    obj_path = path.split(".")[0]
    if obj_path not in wanted:
        eal.delete_asset(obj_path)
        # With git source control on, delete_asset can drop the package from memory but leave a
        # newly added .uasset on disk (it then reappears on the next scan), so remove the file too.
        leftover = unreal.Paths.convert_relative_path_to_full(
            unreal.Paths.project_content_dir() + obj_path[len("/Game/"):] + ".uasset")
        if os.path.exists(leftover):
            os.remove(leftover)
        removed += 1

unreal.log(f"import_vo: {len(tasks)} clips imported, {removed} orphans removed")
