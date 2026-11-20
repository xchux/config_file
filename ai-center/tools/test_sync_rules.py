"""Tests for sync_rules.py. Run: uvx pytest ai-center/tools"""

from __future__ import annotations

from pathlib import Path

import pytest

import sync_rules

AGENTS = "# Title\n\nPreamble.\n\n## A\n- one\n\n## B\n- two\n"


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "AGENTS.md").write_text(AGENTS)
    monkeypatch.setattr(sync_rules, "ROOT", tmp_path)
    monkeypatch.setattr(sync_rules, "SOURCE", tmp_path / "AGENTS.md")
    return tmp_path


def test_body_strips_title_and_preamble() -> None:
    assert sync_rules.body(AGENTS) == "## A\n- one\n\n## B\n- two\n"


def test_body_requires_a_section() -> None:
    with pytest.raises(ValueError, match="no '## ' section"):
        sync_rules.body("# Title only\n")


def test_sync_then_check_is_clean(root: Path) -> None:
    assert sync_rules.main(["x", "--check"]) == 1
    assert sync_rules.main(["x"]) == 0
    mdc = (root / "ide/cursor/rules/general.mdc").read_text()
    assert mdc.startswith("---\n")
    assert "alwaysApply: true" in mdc
    assert "- two" in (root / "agy/rules/general.md").read_text()
    assert sync_rules.main(["x", "--check"]) == 0


def test_check_detects_drift(root: Path) -> None:
    sync_rules.main(["x"])
    (root / "AGENTS.md").write_text(AGENTS + "- three\n")
    assert sync_rules.main(["x", "--check"]) == 1


def test_repo_rules_are_in_sync() -> None:
    assert sync_rules.main(["x", "--check"]) == 0
