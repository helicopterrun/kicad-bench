"""Portability fixes found running the stack on Windows. Each test runs on every OS."""
from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from kicad_bench import init as init_mod
from kicad_bench import stage
from kicad_bench.core import footprints


def test_init_toml_loads_with_backslash_paths():
    """A Windows repo path ("C:\\Users\\...") or a project in a subfolder must not put
    backslashes in a TOML basic string: "\\U" / "\\b" are escapes and the file won't load."""
    repo = Path(r"C:\Users\someone\kicad-stack\board") if sys.platform == "win32" \
        else Path("/home/someone/kicad-stack/board")
    d = {"root_sch": "hardware/board/board.kicad_sch", "pcb": "hardware/board/board.kicad_pcb"}
    for in_repo in (True, False):
        data = tomllib.loads(init_mod._toml("board", repo, d, in_repo))
        assert data["project"]["root_sch"] == "hardware/board/board.kicad_sch"
        if not in_repo:
            assert Path(data["project"]["root"]) == repo


def test_init_discovers_subfolder_project_as_posix(tmp_path):
    proj = tmp_path / "hardware" / "board"
    proj.mkdir(parents=True)
    for ext in (".kicad_pro", ".kicad_sch", ".kicad_pcb"):
        (proj / f"board{ext}").write_text("", encoding="utf-8")
    d = init_mod._discover(tmp_path)
    assert d["root_sch"] == "hardware/board/board.kicad_sch"
    tomllib.loads(init_mod._toml("board", tmp_path, d, False))


def test_pid_alive_does_not_kill_and_sees_dead_pids():
    """On Windows os.kill(pid, 0) TERMINATES the process; the check must only look."""
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        assert stage._pid_alive(child.pid)
        assert child.poll() is None, "liveness check killed the process"
    finally:
        child.kill()
        child.wait()
    assert not stage._pid_alive(child.pid)
    assert stage._pid_alive(os.getpid())


def test_kicad_share_dirs_newest_version_first(tmp_path, monkeypatch):
    if sys.platform != "win32":
        pytest.skip("Program Files layout is Windows-only")
    for v in ("9.0", "10.0"):
        (tmp_path / "KiCad" / v / "share" / "kicad" / "footprints").mkdir(parents=True)
    monkeypatch.setenv("PROGRAMFILES", str(tmp_path))
    monkeypatch.setattr(footprints.shutil, "which", lambda _: None)
    for var in ("KICAD10_FOOTPRINT_DIR", "KICAD9_FOOTPRINT_DIR", "KICAD_FOOTPRINT_DIR"):
        monkeypatch.delenv(var, raising=False)
    assert footprints.system_footprint_dir() == \
        tmp_path / "KiCad" / "10.0" / "share" / "kicad" / "footprints"


def test_kicad10_env_var_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("KICAD10_FOOTPRINT_DIR", str(tmp_path))
    monkeypatch.setenv("KICAD9_FOOTPRINT_DIR", str(tmp_path / "old"))
    assert footprints.system_footprint_dir() == tmp_path
