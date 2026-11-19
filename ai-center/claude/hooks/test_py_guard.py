"""Tests for py_guard.py. Run: uvx pytest ai-center/claude/hooks"""

from __future__ import annotations

import io
import json
import sys
import tempfile
from pathlib import Path

import pytest

import py_guard

needs_ruff = pytest.mark.skipif(py_guard.ruff_cmd() is None, reason="ruff/uvx missing")
SESSION = {"session_id": "s1"}


@pytest.fixture(autouse=True)
def isolated_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(state_dir))
    monkeypatch.delenv("PY_GUARD_DISABLE", raising=False)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "pyproject.toml").write_text(
        '[tool.ruff.lint]\nselect = ["E", "F", "S110"]\n'
    )
    return root


def edit_payload(file_path: Path) -> dict[str, object]:
    return {**SESSION, "tool_input": {"file_path": str(file_path)}}


def test_post_edit_ignores_non_python(project: Path) -> None:
    f = project / "notes.md"
    f.write_text("# hi\n")
    assert py_guard.post_edit(edit_payload(f)) == 0
    assert not py_guard.state_file("s1").exists()


@needs_ruff
def test_post_edit_clean_file_passes_and_is_recorded(project: Path) -> None:
    f = project / "ok.py"
    f.write_text("x  =  1\n")
    assert py_guard.post_edit(edit_payload(f)) == 0
    assert f.read_text() == "x = 1\n"
    assert py_guard.load_state(py_guard.state_file("s1"))["files"] == [str(f)]


@needs_ruff
def test_post_edit_reports_unfixable_violation(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = project / "bad.py"
    f.write_text("try:\n    x = 1\nexcept Exception:\n    pass\n")
    assert py_guard.post_edit(edit_payload(f)) == 2
    assert "S110" in capsys.readouterr().err


def test_stop_without_python_edits_is_noop() -> None:
    assert py_guard.stop(SESSION) == 0


def _record(project: Path, test_src: str, monkeypatch: pytest.MonkeyPatch) -> None:
    test_file = project / "test_x.py"
    test_file.write_text(test_src)
    py_guard.save_state(
        py_guard.state_file("s1"), {"files": [str(test_file)], "blocks": 0}
    )
    monkeypatch.setattr(
        py_guard, "pytest_cmd", lambda _root: [sys.executable, "-m", "pytest"]
    )


def test_stop_passes_and_clears_state(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _record(project, "def test_ok():\n    assert True\n", monkeypatch)
    assert py_guard.stop(SESSION) == 0
    assert not py_guard.state_file("s1").exists()


def test_stop_blocks_on_failure_then_gives_up(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _record(project, "def test_bad():\n    assert 1 == 2\n", monkeypatch)
    for _ in range(py_guard.MAX_STOP_BLOCKS):
        assert py_guard.stop(SESSION) == 2
    assert "test_bad" in capsys.readouterr().err
    assert py_guard.stop(SESSION) == 0
    assert not py_guard.state_file("s1").exists()


def test_main_respects_disable_env(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PY_GUARD_DISABLE", "1")
    payload = json.dumps(edit_payload(project / "a.py"))
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    assert py_guard.main(["py_guard.py", "post-edit"]) == 0


def test_main_rejects_bad_usage() -> None:
    assert py_guard.main(["py_guard.py"]) == 1
