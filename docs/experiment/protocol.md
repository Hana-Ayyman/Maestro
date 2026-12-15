# Maestro Phase IV experiment protocol

**Rubric items:** *Record Experiments for 10 users* (1 pt) and *Writing results of the Experiments using ANOVA* (2 pts).
**Owner:** Adel (analysis), everyone runs sessions. **Script:** [`analysis/anova.py`](../../analysis/anova.py). **Results:** [`results/results.md`](results/results.md) (generated from real sessions only).

## 1. Research question and hypotheses

Does the input method change how fast and how accurately people control Maestro, and how usable they find it?

- **Independent variable:** input method, within subjects, 3 levels:
  1. **Hand** — hand poses (👍 ✊ 👉 …), hold 0.5 s.
  2. **Maestro** — air gestures with the index fingertip, classified by the $1 recognizer.
  3. **Gaze** — look at an item for 0.8 s to highlight it, 👍 to select (other actions with hand poses).
- **Dependent variables:** task completion time (s, successful tasks only), errors per condition, SUS score (0–100).
- **H1:** time differs between the three methods. **H0:** equal means.
- **H2:** errors differ. **H3:** SUS differs.
- Test: one-way **repeated-measures ANOVA** per dependent variable, α = .05, with Bonferroni-corrected pairwise t-tests. If normality fails (Shapiro–Wilk p < .05), the Friedman test is reported as well.

## 2. Participants

- **10 participants**, 18+ years old, normal or corrected vision, no prior use of Maestro. Record age band, gender, handedness and whether they wear glasses (glasses affect gaze).
- IDs `P01`–`P10`. No names in any data file; the consent forms are kept on paper.

## 3. Conditions order (Latin square)

| Participant | Order |
|---|---|
| P01, P04, P07, P10 | Hand → Maestro → Gaze |
| P02, P05, P08 | Maestro → Gaze → Hand |
| P03, P06, P09 | Gaze → Hand → Maestro |

The `/experiment` page picks the order from the participant number automatically (`ui/src/config/experiment.ts`).

## 4. Tasks (same four in every condition)

Each task starts from Home, signed in as the experiment profile. Time limit 120 s per task; a task not finished in time counts as unsuccessful (time not used, errors counted).

| # | Task (read aloud) | Success when |
|---|---|---|
| T1 | "Play the **Workout** playlist." | A song from Workout is playing |
| T2 | "Set the volume to about **30 %**." | Volume is 25–35 % |
| T3 | "Add **Glasshouse** to the **Rainy Days** playlist." | Glasshouse is in Rainy Days |
| T4 | "Delete the **Throwbacks** playlist, then undo it." | Throwbacks deleted and restored |

**Error** = a recognised gesture that moved the participant away from the goal (wrong screen opened, wrong item selected, wrong song played) or an undo used to recover. The page counts gestures that changed nothing towards the goal and undo uses automatically; the experimenter can add a missed error with a key press (`E`).

## 5. Procedure (about 35 minutes per person)

1. Welcome, consent form ([consent-form.md](consent-form.md)), demographics (2 min).
2. Gaze calibration on `/calibrate` (9 dots, 1 min). Repeat if the reported error is above 80 px.
3. For each condition in the participant's order:
   1. Training: 2 minutes free practice with the help screen open.
   2. The four tasks, in order T1–T4, timed by the `/experiment` page.
   3. SUS questionnaire ([sus.md](sus.md)) on the same page.
4. Short interview: "Which method would you use while cooking? Why?" (notes only).
5. Reset the data between participants: `python -m backend.seed --reset` (keeps the experiment tables).

## 6. Setup and recording

- Same laptop, room, lighting and distance (about 1 m) for everyone. Webcam at eye height.
- Run `start-maestro.bat` (server, backend, context, gesture module with all camera features, bridge, web app).
- Each trial is stored by the backend in `data/experiments/trials.csv`; SUS in `data/experiments/sus.csv`; gaze samples per condition in the backend for the heatmaps; the server log in `server/logs/`.
- Screen recording (OBS) with the participant's consent, saved as `recordings/P01_<condition>.mp4` (not committed to git).

## 7. Analysis

```
python analysis/anova.py --trials data/experiments/trials.csv --sus data/experiments/sus.csv --out docs/experiment/results
```

Writes `results.md` with descriptive statistics, assumption checks (Shapiro–Wilk, Mauchly's sphericity with Greenhouse–Geisser correction), the ANOVA table (F, df, p, partial η²), pairwise comparisons and box plots. The heatmaps for the report come from `/heatmap` (filter by condition), exported as PNG into `results/`.

## 8. Threats to validity

- **Learning effects:** controlled by the Latin square and the training minutes.
- **Small sample (n = 10):** report effect sizes and confidence intervals, not only p-values.
- **Gaze accuracy varies with glasses and lighting:** calibration error is recorded per participant.
- **Experimenter bias:** tasks read from the page, same wording for everyone.
