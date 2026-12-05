#!/usr/bin/env python3
"""Claude Code hooks that turn Python rules into deterministic checks.

post-edit (PostToolUse on Edit|MultiEdit|Write):
    ruff format + ruff check --fix the edited .py file, then report whatever
    ruff cannot fix back to the agent (exit 2) and remember the file so the
    stop hook knows tests are due.
stop (Stop):
    if this session edited .py files, run pytest in each affected project and
    block the stop (exit 2) with the failure output; gives up after
    MAX_STOP_BLOCKS attempts so a stuck agent cannot loop forever.

Exit codes follow the Claude Code hook contract: 0 = ok, 2 = feed stderr back
to Claude. Missing tools (ruff, pytest) are skipped, never treated as failure.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

MAX_STOP_BLOCKS = 3
PYTEST_TIMEOUT_S = 270
OUTPUT_TAIL_LINES = 60
PROJECT_MARKERS = ("pyproject.toml", "pytest.ini", "setup.cfg", "tox.ini", "setup.py")
# pytest: 0 = passed, 5 = no tests collected
PYTEST_OK = {0, 5}
COMMANDS = ("post-edit", "stop")


def state_file(session_id: str) -> Path:
    safe = "".join(c for c in session_id if c.isalnum() or c in "-_") or "default"
    return Path(tempfile.gettempdir()) / f"claude-py-guard-{safe}.json"


def load_state(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return {"files": [], "blocks": 0}
    except (OSError, json.JSONDecodeError) as e:
        print(f"py_guard: ignoring unreadable state {path}: {e}", file=sys.stderr)
        return {"files": [], "blocks": 0}


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.write_text(json.dumps(state))


def ruff_cmd() -> list[str] | None:
    if ruff := shutil.which("ruff"):
        return [ruff]
    if uvx := shutil.which("uvx"):
        return [uvx, "ruff"]
    return None


def tail(text: str, n: int = OUTPUT_TAIL_LINES) -> str:
    return "\n".join(text.rstrip().splitlines()[-n:])


def post_edit(payload: dict[str, Any]) -> int:
    file_path = payload.get("tool_input", {}).get("file_path", "")
    if not file_path.endswith(".py") or not Path(file_path).is_file():
        return 0

    path = state_file(payload.get("session_id", ""))
    state = load_state(path)
    if file_path not in state["files"]:
        state["files"].append(file_path)
    save_state(path, state)

    ruff = ruff_cmd()
    if ruff is None:
        return 0
    for fix in (["format", "-q"], ["check", "-q", "--fix"]):
        subprocess.run([*ruff, *fix, file_path], capture_output=True, check=False)
    result = subprocess.run(
        [*ruff, "check", "--output-format", "concise", file_path],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return 0
    if result.returncode == 1:
        print(
            f"ruff found issues it could not auto-fix in {file_path}.\n"
            "Fix the root cause; do not silence them with `# noqa` unless you "
            "explain why.\n\n" + tail(result.stdout),
            file=sys.stderr,
        )
        return 2
    # returncode 2: ruff itself failed (bad config, etc.) -- surface, don't block.
    print(f"py_guard: ruff error: {tail(result.stderr)}", file=sys.stderr)
    return 0


def project_root(file_path: Path) -> Path | None:
    for parent in file_path.parents:
        if any((parent / m).is_file() for m in PROJECT_MARKERS):
            return parent
    return None


def pytest_cmd(root: Path) -> list[str] | None:
    uv = shutil.which("uv")
    if uv and (root / "pyproject.toml").is_file():
        probe = subprocess.run(
            [uv, "run", "--quiet", "python", "-c", "import pytest"],
            cwd=root,
            capture_output=True,
            check=False,
        )
        if probe.returncode == 0:
            return [uv, "run", "--quiet", "pytest"]
    pytest_bin = shutil.which("pytest")
    return [pytest_bin] if pytest_bin else None


def run_pytest(root: Path) -> tuple[bool, str]:
    cmd = pytest_cmd(root)
    if cmd is None:
        return True, ""
    try:
        result = subprocess.run(
            [*cmd, "-q", "-x", "--no-header"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=PYTEST_TIMEOUT_S,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"pytest timed out after {PYTEST_TIMEOUT_S}s"
    if result.returncode in PYTEST_OK:
        return True, ""
    return False, tail(result.stdout + result.stderr)


def stop(payload: dict[str, Any]) -> int:
    path = state_file(payload.get("session_id", ""))
    state = load_state(path)
    if not state["files"]:
        return 0

    roots = {r for f in state["files"] if (r := project_root(Path(f))) is not None}
    failures = []
    for root in sorted(roots):
        ok, output = run_pytest(root)
        if not ok:
            failures.append(f"### {root}\n{output}")

    if not failures:
        path.unlink(missing_ok=True)
        return 0

    state["blocks"] += 1
    if state["blocks"] > MAX_STOP_BLOCKS:
        path.unlink(missing_ok=True)
        print(
            f"py_guard: tests still failing after {MAX_STOP_BLOCKS} attempts; "
            "letting the session stop. Report the failure to the user.",
            file=sys.stderr,
        )
        return 0
    save_state(path, state)
    print(
        "Tests fail after your Python edits. Fix them (or explain to the user "
        "why they fail) before finishing.\n\n" + "\n\n".join(failures),
        file=sys.stderr,
    )
    return 2


def main(argv: list[str]) -> int:
    if argv[1:] not in ([c] for c in COMMANDS):
        print(
            "usage: py_guard.py post-edit|stop  (hook JSON on stdin)", file=sys.stderr
        )
        return 1
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        print(f"py_guard: invalid hook input: {e}", file=sys.stderr)
        return 1
    if os.environ.get("PY_GUARD_DISABLE") == "1":
        return 0
    return post_edit(payload) if argv[1] == "post-edit" else stop(payload)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
