"""The release archive ships the licence and notices with the integration.

HACS and the Marketplace install only `custom_components/music_assistant`
from `music_assistant.zip`, so LICENSE and NOTICE.md must be inside that
folder for every installed copy to carry them. These tests pin the copies to
the root files and build the archive the release workflow publishes.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import shutil
import sys
from types import ModuleType
import zipfile

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
COMPONENT = REPOSITORY / "custom_components" / "music_assistant"
LICENCE_FILES = ("LICENSE", "NOTICE.md")


def _load_build_script() -> ModuleType:
    """Import scripts/build_release_artifacts.py, which is not a package."""
    scripts = str(REPOSITORY / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location(
        "build_release_artifacts", REPOSITORY / "scripts" / "build_release_artifacts.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("name", LICENCE_FILES)
def test_component_copy_matches_root(name: str) -> None:
    """The installed folder carries a byte-identical copy of each root file."""
    assert (COMPONENT / name).read_bytes() == (REPOSITORY / name).read_bytes()


def test_licence_is_apache() -> None:
    """The root licence is the Apache License 2.0 text."""
    text = (REPOSITORY / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in text
    assert "Version 2.0, January 2004" in text


def test_archive_contains_licence_files(tmp_path: Path) -> None:
    """The built music_assistant.zip has LICENSE and NOTICE.md at its root."""
    build = _load_build_script()
    output = tmp_path / "music_assistant.zip"
    build.build_archive(REPOSITORY, output)
    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
        for name in LICENCE_FILES:
            assert name in names
            assert archive.read(name) == (REPOSITORY / name).read_bytes()
    assert "manifest.json" in names


@pytest.mark.parametrize("name", LICENCE_FILES)
def test_guard_rejects_missing_or_stale_copy(tmp_path: Path, name: str) -> None:
    """The release guard fails when a copy is missing or out of date."""
    build = _load_build_script()
    source = tmp_path / "component"
    source.mkdir()
    for licence_file in LICENCE_FILES:
        shutil.copyfile(REPOSITORY / licence_file, tmp_path / licence_file)
        shutil.copyfile(REPOSITORY / licence_file, source / licence_file)
    build.validate_licence_copies(tmp_path, source)

    (source / name).write_text("stale\n", encoding="utf-8")
    with pytest.raises(ValueError, match="differs"):
        build.validate_licence_copies(tmp_path, source)

    (source / name).unlink()
    with pytest.raises(ValueError, match="ship without it"):
        build.validate_licence_copies(tmp_path, source)
