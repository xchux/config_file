---
name: project-verification
description: Build or refresh a project's reusable verification lever — a small committed CLI that drives the real app (web, CLI, API, or hardware) and returns evidence — plus a user-facing feature map (docs/feature-map.md). Use when the user asks to "set up verification", "make the agent prove it works", "build a feature map", "add a smoke test / e2e check", "how do I know this still works", or when a project has no repeatable way to check changes beyond unit tests. Also use to update the map after features change. Not for one-off checks: to verify the current change once, use verification-loop; to just launch the app, use run.
---

# Project Verification

Goal: any agent (or human) can prove a change works by running one command against
the real product, and knows where every feature lives. Unit tests prove code; this
proves behavior.

Two artifacts, both committed to the project:

1. **Verification CLI** — `scripts/verify` (or `tools/verify.py`, matching the repo's
   conventions). Deterministic, scriptable, quiet on success, loud on failure.
2. **Feature map** — `docs/feature-map.md`. One entry per user-facing feature.

## Mode A: create

1. **Find the real surface.** Read the README, entry points, and run config. Decide
   what "using the product" means here: CLI invocation, HTTP API, web UI, desktop app,
   firmware over serial, instrument over SCPI/USB/LAN, library API. Ask the user only
   if several are plausible. For hardware, see "Hardware & side effects" below.
2. **Run it once by hand.** Start the app the way a user would. Record the exact
   commands, env vars, ports, and anything that failed. If it cannot be started,
   stop and report — that is the first bug.
3. **Write the CLI.** Smallest set of subcommands that cover the surface, e.g.:
   - `verify up` / `verify down` — start/stop the app (idempotent).
   - `verify smoke` — hit every critical path once; exit non-zero on failure.
   - `verify <feature>` — exercise one feature and print evidence: response bodies,
     exit codes, log excerpts, screenshot paths (web/desktop: Playwright MCP or a
     Playwright script).
   Rules: no interactive prompts, stable output, artifacts under one directory
   (e.g. `.verify/`, gitignored), clear error messages that say what to fix.
4. **Write the feature map** using the template below. Derive entries from routes,
   commands, menus, and docs — then confirm each by actually reaching it with the CLI.
   First pass: only the 5–10 most critical features (the ones expensive to break).
   List the rest under `## Not yet mapped` (names only) for Mode B to fill in later.
5. **Prove the lever.** Run `verify smoke` and paste the output. Then show it can
   fail: first try a known-bad input (wrong port, invalid argument, missing file).
   Only if no such input exists, break the code temporarily — `git stash` any
   pending work first, make the break, and show the failure. Then ask the user
   before restoring (name the file and the exact commands); only after they agree,
   run `git checkout -- <file>` and `git stash pop`, and confirm `git status`
   matches the starting state.
6. **Wire it in.** Add one line to the project's `AGENTS.md`/`CLAUDE.md`:
   "Before declaring done, run `scripts/verify smoke` (and `verify <feature>` for the
   feature you touched) and include the output."

## Mode B: maintain

Run after feature work, or when the user asks to refresh.

1. `git log` / diff since the map's `Last verified` date; list touched features.
2. For each: re-run its `verify` command; update steps, controls, and traps that
   changed; add new features; delete removed ones.
3. Update `Last verified` and report what changed. Never edit an entry you did not
   re-verify.

## Feature map template

```markdown
# Feature Map
Last verified: YYYY-MM-DD (commit abc1234)

## <Feature name>
- What: one sentence, from the user's point of view.
- Reach: how a user gets there (URL / command / menu path).
- Control: flags, inputs, feature toggles, test accounts (env var names only,
  e.g. `$APP_TEST_USER` — never write the actual credential values here).
- Verify: `scripts/verify <feature>` — what success looks like.
- Traps: known gotchas (slow startup, needs seed data, flaky on WSL, ...).
- Code: main entry files (paths only).
```

## Hardware & side effects

For projects that drive physical devices (RF modules, instruments, EVBs, firmware):

- **No device present:** fall back to a simulator, mock transport, or dry-run mode.
  Mark every result produced this way as `UNVERIFIED (no device)` in the output and
  in the report — never present it as a pass against real hardware.
- **Read-only vs. state-changing:** split commands into read-only (query ID, read
  status/registers, list devices) and state-changing (enable RF/power output, write
  config, flash firmware, change persistent settings).
- `verify smoke` contains **only read-only** checks, so it is safe to run unattended.
- State-changing commands live in separate subcommands (e.g. `verify rf-on`), require
  an explicit flag such as `--i-have-hardware`, and the agent must ask the user before
  running them. Every one restores a safe state on exit (output off, defaults restored),
  including on failure.
- Record the required setup (device model, firmware version, cabling, load/attenuator)
  in the feature entry's `Traps`.

## Principles

- Evidence over claims: done = command output, screenshot, or log the user can rerun.
- Build the lever: if you repeat a manual check twice, put it in the CLI.
- The live app is the source of truth; the map is cached memory of it — re-verify,
  don't trust stale entries.
- Keep heavy verification for expensive-to-break areas; a smoke run should take
  seconds, not minutes.
