"""Results of the Maestro experiment with repeated-measures ANOVA (Phase IV rubric item
*Writing results of the Experiments using Anova*). Protocol: docs/experiment/protocol.md.

Design: one within-subjects factor, input method (hand / maestro / gaze), 10 participants.
For each dependent variable (task time, errors, SUS score):
  1. descriptive statistics per method (mean, SD, 95 % CI);
  2. assumptions: Shapiro-Wilk per method, Mauchly's test of sphericity;
  3. one-way repeated-measures ANOVA (pingouin.rm_anova), Greenhouse-Geisser corrected when
     sphericity is violated; effect sizes partial eta squared (SS_effect / (SS_effect + SS_error))
     and generalized eta squared;
  4. pairwise paired t-tests with Bonferroni correction (and Hedges' g);
  5. the Friedman test as the non-parametric check when normality fails.
Writes results.md and one box plot per variable.

    python analysis/anova.py --trials data/experiments/trials.csv --sus data/experiments/sus.csv \
                             --out docs/experiment/results
(trials.csv / sus.csv: the backend's GET /experiments/trials.csv and /experiments/sus.csv)
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CONDITIONS = ["hand", "maestro", "gaze"]
LABELS = {"hand": "Hand poses", "maestro": "Maestro ($1)", "gaze": "Gaze + 👍"}
DVS = {
    "time": ("Task completion time (s)", "mean time of the successful tasks per participant and method"),
    "errors": ("Errors", "corrections (✊/Z back, undo) and experimenter-marked errors, summed over the 4 tasks"),
    "sus": ("SUS score (0-100)", "System Usability Scale after each method"),
}
SHORT = {"time": "task completion time", "errors": "errors", "sus": "the SUS score"}
ALPHA = 0.05


def sus_score(answers):
    a = list(answers)
    return ((sum(a[0::2]) - 5) + (25 - sum(a[1::2]))) * 2.5


def _read(path):
    return pd.read_csv(path, comment="#")


def is_fake(*paths):
    return any(Path(p).read_text(encoding="utf-8").startswith("# FAKE") for p in paths)


def simulated_note(*paths):
    """The "#" lines of analysis/simulate.py's files (what is simulated and assumed), or []."""
    for p in paths:
        text = Path(p).read_text(encoding="utf-8")
        if text.startswith("# SIMULATED"):
            return [line[2:] for line in text.splitlines() if line.startswith("# ")]
    return []


def load(trials_csv, sus_csv):
    """One row per participant x method: time, errors, sus, success rate."""
    t = _read(trials_csv)
    t["success"] = t["success"].astype(int)
    agg = t.groupby(["participant", "condition"]).agg(
        errors=("errors", "sum"), success_rate=("success", "mean")).reset_index()
    ok = t[t["success"] == 1].groupby(["participant", "condition"])["duration_s"].mean().rename("time").reset_index()
    df = agg.merge(ok, on=["participant", "condition"], how="left")
    s = _read(sus_csv)
    s["sus"] = s[[f"q{i}" for i in range(1, 11)]].apply(sus_score, axis=1)
    df = df.merge(s[["participant", "condition", "sus"]], on=["participant", "condition"], how="left")
    return df[df["condition"].isin(CONDITIONS)].reset_index(drop=True)


def analyze(df, dv):
    import pingouin as pg
    from scipy import stats

    d = df[["participant", "condition", dv]].dropna()
    complete = d.groupby("participant")["condition"].nunique().eq(len(CONDITIONS))
    d = d[d["participant"].isin(complete[complete].index)]
    n = d["participant"].nunique()
    desc = {}
    for c in CONDITIONS:
        x = d.loc[d["condition"] == c, dv]
        sem = x.std(ddof=1) / max(len(x), 1) ** 0.5
        ci = stats.t.ppf(0.975, max(len(x) - 1, 1)) * sem
        desc[c] = {"mean": x.mean(), "sd": x.std(ddof=1), "ci_low": x.mean() - ci, "ci_high": x.mean() + ci}
    normality = {c: float(stats.shapiro(d.loc[d["condition"] == c, dv])[1]) if n >= 3 else float("nan")
                 for c in CONDITIONS}
    spher = pg.sphericity(d, dv=dv, within="condition", subject="participant")
    aov = pg.rm_anova(d, dv=dv, within="condition", subject="participant", correction=True, detailed=True)
    row = aov[aov["Source"] == "condition"].iloc[0]
    gg = not bool(spher.spher)
    p_unc = float(row["p_unc"] if "p_unc" in row else row["p-unc"])
    p_gg = float(row.get("p_GG_corr", row.get("p-GG-corr", p_unc)))
    eps = float(row.get("eps", 1.0))
    err = aov[aov["Source"] == "Error"].iloc[0]
    df1, df2 = int(row["DF"]), int(err["DF"])
    np2 = float(row["SS"]) / (float(row["SS"]) + float(err["SS"]))      # partial eta squared
    ng2 = float(row["ng2"]) if "ng2" in row else float("nan")             # generalized eta squared (pingouin)
    post = pg.pairwise_tests(d, dv=dv, within="condition", subject="participant", padjust="bonf", effsize="hedges")
    wide = d.pivot(index="participant", columns="condition", values=dv)[CONDITIONS]
    fr = stats.friedmanchisquare(*[wide[c] for c in CONDITIONS])
    return {
        "dv": dv, "n": n, "descriptives": desc, "normality": normality,
        "sphericity_p": float(spher.pval), "sphericity_W": float(spher.W), "gg": gg, "eps": eps,
        "anova": {"F": float(row["F"]), "df1": df1, "df2": df2, "p": p_gg if gg else p_unc,
                  "df1_gg": df1 * eps, "df2_gg": df2 * eps, "np2": np2, "ng2": ng2},
        "posthoc": [{"a": r["A"], "b": r["B"], "t": float(r["T"]), "p_bonf": float(r.get("p_corr", r.get("p-corr"))),
                     "g": float(r["hedges"])} for _, r in post.iterrows()],
        "friedman_chi2": float(fr.statistic), "friedman_p": float(fr.pvalue),
    }


def _p(p):
    return "p < .001" if p < 0.001 else f"p = {p:.3f}".replace("0.", ".")


def _sentence(res):
    a = res["anova"]
    name = SHORT[res["dv"]]
    dfs = f"{a['df1_gg']:.2f}, {a['df2_gg']:.2f}" if res["gg"] else f"{a['df1']}, {a['df2']}"
    sig = a["p"] < ALPHA
    s = (f"The input method {'had' if sig else 'did not have'} a significant effect on {name}, "
         f"F({dfs}) = {a['F']:.2f}, {_p(a['p'])}, ηp² = {a['np2']:.2f}"
         + (" (Greenhouse–Geisser corrected)" if res["gg"] else "") + ".")
    if sig:
        diffs = [f"{LABELS[x['a']]} vs {LABELS[x['b']]} ({_p(x['p_bonf'])}, g = {x['g']:.2f})"
                 for x in res["posthoc"] if x["p_bonf"] < ALPHA]
        s += " Bonferroni-corrected pairwise tests: " + ("; ".join(diffs) if diffs else "no pair differed after correction") + "."
    return s


def _figure(df, dv, out, simulated):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4), dpi=150)
    data = [df.loc[df["condition"] == c, dv].dropna() for c in CONDITIONS]
    ax.boxplot(data, tick_labels=[LABELS[c].replace("👍", "thumb") for c in CONDITIONS], patch_artist=True,
               boxprops={"facecolor": "#A58BFF"}, medianprops={"color": "#111"})
    for i, x in enumerate(data, start=1):
        ax.scatter([i] * len(x), x, color="#7C5CFF", s=14, zorder=3)
    ax.set_ylabel(DVS[dv][0])
    ax.set_title(f"{DVS[dv][0]} by input method")
    fig.tight_layout(rect=(0, 0.05, 1, 1) if simulated else None)
    if simulated:
        fig.text(0.5, 0.015, "Simulated data, based on one pilot session", ha="center", fontsize=8, color="#555")
    fig.savefig(out / f"fig_{dv}.png")
    plt.close(fig)


def report(results, df, out, fake, simulated):
    lines = ["# Maestro experiment: " + ("simulation study based on a pilot session" if simulated else "results"), ""]
    if simulated:
        lines += ["**Data.** " + " ".join(simulated[1:]), ""]
    if fake:
        lines += ["> **FAKE DATA. This file was generated from test data and must not be used in the report.**", ""]
    n = results[0]["n"]
    lines += [f"One-way repeated-measures ANOVA, within-subjects factor *input method* (3 levels), n = {n} {'simulated ' if simulated else ''}participants, α = {ALPHA}.",
              "Protocol: [protocol.md](../protocol.md).", ""]
    if n < 10:
        lines += [f"> Note: the time analysis uses {n} of the simulated participants; the others completed no task with one of the methods." if simulated
                  else f"> Note: only {n} participants so far (the protocol plans 10).", ""]
    for res in results:
        dv = res["dv"]
        title, how = DVS[dv]
        lines += [f"## {title}", "", f"*{how}.*", "", "| Method | Mean | SD | 95 % CI | Shapiro–Wilk |", "|---|---|---|---|---|"]
        for c in CONDITIONS:
            d = res["descriptives"][c]
            lines.append(f"| {LABELS[c]} | {d['mean']:.2f} | {d['sd']:.2f} | [{d['ci_low']:.2f}, {d['ci_high']:.2f}] | {_p(res['normality'][c])} |")
        a = res["anova"]
        lines += ["", f"Mauchly's test of sphericity: W = {res['sphericity_W']:.3f}, {_p(res['sphericity_p'])}"
                  + (f" → violated, Greenhouse–Geisser ε = {res['eps']:.3f}." if res["gg"] else " → assumption met."), "",
                  "| Source | df | F | p | ηp² | ηG² |", "|---|---|---|---|---|---|",
                  f"| Input method | {a['df1']}, {a['df2']} | {a['F']:.2f} | {_p(a['p'])} | {a['np2']:.3f} | {a['ng2']:.3f} |", "",
                  "Pairwise comparisons (paired t-tests, Bonferroni):", "", "| Pair | t | p (Bonferroni) | Hedges' g |", "|---|---|---|---|"]
        for x in res["posthoc"]:
            lines.append(f"| {LABELS[x['a']]} vs {LABELS[x['b']]} | {x['t']:.2f} | {_p(x['p_bonf'])} | {x['g']:.2f} |")
        normal = all(p >= ALPHA for p in res["normality"].values())
        lines += ["", f"Friedman test (non-parametric check): χ²(2) = {res['friedman_chi2']:.2f}, {_p(res['friedman_p'])}"
                  + ("" if normal else " — normality was violated for at least one method, so this result is reported alongside the ANOVA."), "",
                  f"**{'Simulated result' if simulated else 'Result'}.** {_sentence(res)}", "", f"![{title}](fig_{dv}.png)", ""]
    sr = df.groupby("condition")["success_rate"].mean()
    lines += ["## Task success", "", "| Method | Tasks completed |", "|---|---|"]
    lines += [f"| {LABELS[c]} | {100 * sr.get(c, float('nan')):.0f} % |" for c in CONDITIONS]
    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(trials_csv, sus_csv, out, allow_fake=True):
    df = load(trials_csv, sus_csv)
    n = df["participant"].nunique()
    if n < 2:
        sys.exit(f"Only {n} participant(s): repeated-measures ANOVA needs at least 2 (the protocol plans 10).")
    if n < 10:
        print(f"warning: {n} participants (the protocol plans 10)")
    fake = is_fake(trials_csv, sus_csv)
    if fake and not allow_fake:
        sys.exit("These are FAKE data files (first line '# FAKE'). Use the real experiment CSVs.")
    simulated = simulated_note(trials_csv, sus_csv)
    out = Path(out)
    if simulated and out.resolve() == (ROOT / "docs" / "experiment" / "results").resolve():
        sys.exit("docs/experiment/results is for real sessions only. Use --out docs/experiment/simulation.")
    out.mkdir(parents=True, exist_ok=True)
    results = [analyze(df, dv) for dv in DVS]
    for dv in DVS:
        _figure(df, dv, out, simulated)
    report(results, df, out, fake, simulated)
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trials", required=True)
    ap.add_argument("--sus", required=True)
    ap.add_argument("--out", default=str(ROOT / "docs" / "experiment" / "results"))
    ap.add_argument("--allow-fake", action="store_true", help="only for trying the script on analysis/make_fake_data.py output")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")      # η and χ crash a Windows code page
    for r in run(a.trials, a.sus, a.out, allow_fake=a.allow_fake):
        print(_sentence(r))
    print(f"wrote {Path(a.out) / 'results.md'}")


if __name__ == "__main__":
    main()
