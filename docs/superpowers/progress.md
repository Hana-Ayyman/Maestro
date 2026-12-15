# Phase IV progress ledger — plan: docs/superpowers/plans/2026-12-15-phase4.md

How to resume (another account / teammate): read the spec (`docs/superpowers/specs/2026-12-15-phase4-design.md`), then the plan's "Repo mapping" section, then this file. Work on branch `phase4`. Tasks with a `Task N: complete` line are done; continue at the first task without one. After each task: run its tests, add its line here, commit, push, open a PR into `main` and merge it (merge commit, keep the branch).

## Rulings
- Setup: Ruling: the GitHub repo (not the old local folder) is the base; Phase IV extends the team's existing modules — see the plan's "Repo mapping". Cost if wrong: none to teammates' code beyond additive changes, which owners review.
- Setup: Ruling: camera features run inside the gesture module's process (it already owns the webcam) and send with `source: "gesture"`. Cost if wrong: one process to restart if a stage crashes; each stage is isolated with try/except and can be turned off by flag.

## Tasks
- Task 2 (server): complete — extended ROUTES/REQUIRED/replay for Phase IV types. Tests: `python server/test_server.py` → 9 OK; `python server/test_server_phase4.py` → 26 OK (includes the 9 inherited).
