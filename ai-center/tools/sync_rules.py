#!/usr/bin/env python3
"""Generate per-tool rule files from AGENTS.md so they cannot drift.

    python3 tools/sync_rules.py          # rewrite generated files
    python3 tools/sync_rules.py --check  # exit 1 if any file is stale

Targets (copied per repo, see README): agy/rules/general.md and
ide/cursor/rules/general.mdc. Language-specific rules such as
ide/cursor/rules/python.mdc stay hand-written.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "AGENTS.md"
NOTICE = (
    "<!-- Generated from ai-center/AGENTS.md by tools/sync_rules.py; do not edit. -->"
)


def body(agents_md: str) -> str:
    """AGENTS.md without its title/preamble: everything from the first `## `."""
    start = agents_md.find("\n## ")
    if start == -1:
        msg = "AGENTS.md has no '## ' section"
        raise ValueError(msg)
    return agents_md[start + 1 :].rstrip() + "\n"


def render(agents_md: str) -> dict[Path, str]:
    rules = body(agents_md)
    return {
        ROOT / "agy/rules/general.md": (
            "# General Rules (agy / Antigravity workspace rule"
            " — copy to <repo>/.agents/rules/)\n\n"
            f"{NOTICE}\n\n{rules}"
        ),
        ROOT / "ide/cursor/rules/general.mdc": (
            "---\n"
            "description: Global working conventions (generated from AGENTS.md)\n"
            "alwaysApply: true\n"
            "---\n\n"
            f"{NOTICE}\n\n{rules}"
        ),
    }


def main(argv: list[str]) -> int:
    check = "--check" in argv[1:]
    stale = []
    for path, content in render(SOURCE.read_text(encoding="utf-8")).items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        stale.append(path.relative_to(ROOT))
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    for rel in stale:
        print(f"{'stale' if check else 'synced'}  {rel}")
    if check and stale:
        print("run: python3 tools/sync_rules.py", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
