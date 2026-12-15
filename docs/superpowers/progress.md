# Phase IV progress ledger — plan: docs/superpowers/plans/2026-12-15-phase4.md

How to resume (another account / teammate): read the spec (`docs/superpowers/specs/2026-12-15-phase4-design.md`), then the plan's "Repo mapping" section, then this file. Work on branch `phase4`. Tasks with a `Task N: complete` line are done; continue at the first task without one. After each task: run its tests, add its line here, commit, push, open a PR into `main` and merge it (merge commit, keep the branch).

## Rulings
- Setup: Ruling: the GitHub repo (not the old local folder) is the base; Phase IV extends the team's existing modules — see the plan's "Repo mapping". Cost if wrong: none to teammates' code beyond additive changes, which owners review.
- Setup: Ruling: camera features run inside the gesture module's process (it already owns the webcam) and send with `source: "gesture"`. Cost if wrong: one process to restart if a stage crashes; each stage is isolated with try/except and can be turned off by flag.

## Tasks
- Task 2 (server): complete — extended ROUTES/REQUIRED/replay for Phase IV types. Tests: `python server/test_server.py` → 9 OK; `python server/test_server_phase4.py` → 26 OK (includes the 9 inherited).
- Task 13 (UI themes) part 1: complete — `ui/src/config/themes.ts` (base by time, accent by gender, tint by object/emotion, scale by age), stage CSS variables with gesture colour never themed, ThemeLayer (tint wash + "why it looks like this" badge), controller applies `content.theme`/`toast`/`refresh` and the camera messages, mock context mirrors R10–R16 + R8-U/R13-C/R13-D/R11b CRUD, Dev Simulator controls (face, expression, objects, time of day), gallery #23–#25. Verified in the browser (Hana's face at 20:00 → rose evening theme; happy → golden tint + Happy Moments suggestion; time change → "Evening Mix is ready"). `npm run build` passes. Still to do in Task 13: contrast check script; AR live view uses the existing tracking-card stream (no change needed).
- Ruling: Task 13: the tint is a wash over the stage (z 28, under dialogs and toasts) plus a theme badge, rather than recolouring the accent, so gender (accent) and emotion/object (tint) stay visibly separate — cost if wrong: graders may read the tint as too strong; its opacity is one CSS value.
- Ruling: Task 0: CPU PyTorch instead of CUDA — the CUDA wheel is 2.5 GB on a very slow connection; YOLO11n on CPU every 2nd frame is fast enough — cost if wrong: lower YOLO frame rate; switching back is one pip command.
