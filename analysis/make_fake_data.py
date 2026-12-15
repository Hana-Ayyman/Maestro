"""FAKE experiment data, only for testing analysis/anova.py. Never use it in a report.

Every file it writes starts with a "# FAKE" line, and anova.py refuses to write a report
from such files unless --allow-fake is given (the tests use that).

    python -m analysis.make_fake_data --out data/fake
"""
import argparse
from pathlib import Path

import numpy as np

TASKS = ["play_playlist", "set_volume", "add_song", "delete_undo"]
BASE_S = {"play_playlist": 12.0, "set_volume": 9.0, "add_song": 25.0, "delete_undo": 18.0}
ORDERS = [["hand", "maestro", "gaze"], ["maestro", "gaze", "hand"], ["gaze", "hand", "maestro"]]
HEADER = "# FAKE DATA for testing analysis/anova.py only. Not experiment results."


def make_fake(out, seed=0, n=10, maestro_slowdown=1.15, gaze_slowdown=1.3):
    rng = np.random.default_rng(seed)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    slow = {"hand": 1.0, "maestro": maestro_slowdown, "gaze": gaze_slowdown}
    trials = [HEADER, "participant,condition,order,task,start_ts,end_ts,duration_s,errors,undo_count,success"]
    sus = [HEADER, "participant,condition," + ",".join(f"q{i}" for i in range(1, 11))]
    t = 1_800_000_000.0
    for p in range(1, n + 1):
        pid = f"P{p:02d}"
        speed = rng.normal(1.0, 0.15)                     # some people are faster overall
        for order, cond in enumerate(ORDERS[(p - 1) % 3], start=1):
            for task in TASKS:
                d = max(2.0, BASE_S[task] * speed * slow[cond] * rng.normal(1.0, 0.12))
                errors = int(rng.poisson(0.4 * slow[cond]))
                trials.append(f"{pid},{cond},{order},{task},{t:.3f},{t + d:.3f},{d:.3f},{errors},{int(rng.random() < .2)},1")
                t += d + 5
            level = 4.0 - (slow[cond] - 1.0) * 3 + rng.normal(0, 0.3)
            answers = [int(np.clip(round(level + rng.normal(0, .5)) if i % 2 == 0 else round(6 - level + rng.normal(0, .5)), 1, 5))
                       for i in range(10)]
            sus.append(f"{pid},{cond}," + ",".join(map(str, answers)))
    tp, sp = out / "fake_trials.csv", out / "fake_sus.csv"
    tp.write_text("\n".join(trials) + "\n", encoding="utf-8")
    sp.write_text("\n".join(sus) + "\n", encoding="utf-8")
    return tp, sp


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/fake")
    ap.add_argument("--n", type=int, default=10)
    a = ap.parse_args()
    print(*make_fake(a.out, n=a.n), sep="\n")
