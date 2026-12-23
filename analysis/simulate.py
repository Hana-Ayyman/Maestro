"""SIMULATED participants based on one real pilot session, to demonstrate analysis/anova.py.

These are not people. Every file starts with "# SIMULATED", the IDs are S01.. (real ones are
P01..), and anova.py puts the label on the report and on every figure.

    python -m analysis.simulate --pilot P01
    python analysis/anova.py --trials docs/experiment/simulation/simulated_trials.csv \
        --sus docs/experiment/simulation/simulated_sus.csv --out docs/experiment/simulation

One pilot says nothing about how much people differ, so the spreads below are assumptions.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.make_fake_data import ORDERS, TASKS

ROOT = Path(__file__).resolve().parent.parent
LIMIT_S = 120.0
PERSON_SD, TRIAL_SD, SUS_SD = 0.25, 0.30, 0.8      # assumed: log-time between people, between trials; SUS answer points


def simulate(trials_csv, sus_csv, out, pilot="P01", n=10, seed=2026):
    rng = np.random.default_rng(seed)
    t = pd.read_csv(trials_csv)
    t = t[t["participant"] == pilot].drop_duplicates(["condition", "task"], keep="last").set_index(["condition", "task"])
    s = pd.read_csv(sus_csv)
    s = s[s["participant"] == pilot].drop_duplicates("condition", keep="last").set_index("condition")
    if len(t) != 12 or len(s) != 3:
        raise SystemExit(f"{pilot} is not a complete session: {len(t)}/12 tasks, {len(s)}/3 questionnaires")

    def typical(cond, task):
        """The pilot's time; where the pilot failed, the mean of their successes at that task."""
        if t.loc[(cond, task), "success"]:
            return t.loc[(cond, task), "duration_s"]
        same = t.xs(task, level="task")
        return same.loc[same["success"] == 1, "duration_s"].mean()

    # Rates from 4 pilot trials, pulled away from 0 and 1 (Laplace for success, +0.5 for errors).
    p_ok = {c: (t.loc[c, "success"].sum() + 1) / 6 for c in ORDERS[0]}
    err = {c: (t.loc[c, "errors"].sum() + 0.5) / 4 for c in ORDERS[0]}
    head = [
        "# SIMULATED DATA. These are not real participants.",
        f"# {n} simulated participants (S01-S{n:02d}) generated from one real pilot session ({pilot}), seed {seed}.",
        "# From the pilot: typical time per method and task, success and error rates per method, questionnaire answers.",
        f"# Assumed, not measured: spread between people (SD {PERSON_SD} of log time), between trials (SD {TRIAL_SD} of log time), and of each SUS answer (SD {SUS_SD}).",
        "# It demonstrates the analysis. Differences between methods repeat the pilot and say nothing about users in general.",
    ]
    trials = head + ["participant,condition,order,task,start_ts,end_ts,duration_s,errors,undo_count,success"]
    sus = head + ["participant,condition," + ",".join(f"q{i}" for i in range(1, 11))]
    for p in range(1, n + 1):
        speed, clock = rng.normal(0, PERSON_SD), 0.0          # start_ts counts from 0: no invented dates
        for order, c in enumerate(ORDERS[(p - 1) % 3], start=1):
            for task in TASKS:
                d = typical(c, task) * np.exp(speed + rng.normal(0, TRIAL_SD))
                ok = d < LIMIT_S and rng.random() < p_ok[c]
                d = d if ok else LIMIT_S
                trials.append(f"S{p:02d},{c},{order},{task},{clock:.3f},{clock + d:.3f},{d:.3f},{rng.poisson(err[c])},0,{int(ok)}")
                clock += d + 5
            q = [int(np.clip(round(s.loc[c, f'q{i}'] + rng.normal(0, SUS_SD)), 1, 5)) for i in range(1, 11)]
            sus.append(f"S{p:02d},{c}," + ",".join(map(str, q)))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tp, sp = out / "simulated_trials.csv", out / "simulated_sus.csv"
    tp.write_text("\n".join(trials) + "\n", encoding="utf-8")
    sp.write_text("\n".join(sus) + "\n", encoding="utf-8")
    return tp, sp


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pilot", default="P01")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--out", default=str(ROOT / "docs" / "experiment" / "simulation"))
    a = ap.parse_args()
    data = ROOT / "data" / "experiments"
    print(*simulate(data / "trials.csv", data / "sus.csv", a.out, a.pilot, a.n), sep="\n")
