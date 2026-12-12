"""The automatic sheet follows Settings and Folder its run; Fine-tune asks before it downloads its editor and reports its exports."""
from pathlib import Path
import shutil
import subprocess


def _run(name):
    node = shutil.which("node")
    if node is None:
        return
    script = Path(__file__).parent / "js" / name
    result = subprocess.run([node, "--experimental-vm-modules", str(script)],
                            text=True, capture_output=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr


def test_automatic_sheet_sends_the_settings_and_no_folder_choice():
    _run("automatic_settings.cjs")


def test_editor_download_waits_for_a_click_and_names_its_size():
    _run("editor_download.cjs")


def test_editor_export_is_reported_and_the_working_photo_stays_selected():
    _run("editor_export.cjs")


def test_selection_setup_shows_each_step_and_keeps_no_token():
    _run("selection_setup.cjs")


def test_folder_scenes_tiles_filter_set_scene_and_undo():
    _run("folder_scenes.cjs")


def test_the_scene_choices_are_the_engines():
    import re
    from typing import get_args
    from autoedit.contract import RunConfig
    source = (Path(__file__).parents[1] / "src" / "autoedit" / "web" / "static" / "app" / "scenes.js").read_text(encoding="utf-8")
    block = source[source.index("export const SCENES = ["):source.index("];", source.index("export const SCENES = ["))]
    offered = re.findall(r"\['([a-z]*)', '", block)
    engine = [value for part in get_args(RunConfig.model_fields["scene"].annotation) for value in get_args(part)]
    assert offered[0] == "" and sorted(offered[1:]) == sorted(engine), (offered, engine)


def test_folder_shows_an_automatic_run_as_the_sheet_edited_it():
    _run("automatic_result.cjs")


def test_automatic_sheet_offers_to_finish_an_unfinished_export():
    _run("batch_resume.cjs")


def test_fine_tune_export_records_the_stage_it_was_opened_with():
    _run("editor_manual.cjs")
