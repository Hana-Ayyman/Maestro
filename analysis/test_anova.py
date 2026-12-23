from pathlib import Path

import pandas as pd
import pytest

from analysis.anova import analyze, load, run, sus_score
from analysis.make_fake_data import make_fake


def test_sus_score_formula():
    assert sus_score([3] * 10) == 50.0
    assert sus_score([5, 1, 5, 1, 5, 1, 5, 1, 5, 1]) == 100.0
    assert sus_score([1, 5, 1, 5, 1, 5, 1, 5, 1, 5]) == 0.0


def test_fake_data_first_line_says_FAKE(tmp_path):
    trials, sus = make_fake(tmp_path, seed=1)
    assert trials.read_text().splitlines()[0].startswith("# FAKE")
    assert sus.read_text().splitlines()[0].startswith("# FAKE")


def test_load_aggregates_per_participant_and_condition(tmp_path):
    trials, sus = make_fake(tmp_path, seed=1, n=10)
    df = load(trials, sus)
    assert len(df) == 30
    assert set(df.columns) >= {"participant", "condition", "time", "errors", "sus"}
    assert df.groupby("participant").size().eq(3).all()


def test_detects_planted_effect(tmp_path):
    trials, sus = make_fake(tmp_path, seed=2, n=10, gaze_slowdown=1.3)
    res = analyze(load(trials, sus), "time")
    assert res["anova"]["p"] < 0.05
    assert res["anova"]["df1"] == 2 and res["anova"]["df2"] == 18
    assert 0 <= res["anova"]["np2"] <= 1
    assert len(res["posthoc"]) == 3


def test_partial_eta_squared_is_ss_effect_over_effect_plus_error(tmp_path):
    import pingouin as pg
    trials, sus = make_fake(tmp_path, seed=2, n=10, gaze_slowdown=1.3)
    df = load(trials, sus)
    aov = pg.rm_anova(df.dropna(), dv="time", within="condition", subject="participant", detailed=True)
    ss_eff, ss_err = aov["SS"].iloc[0], aov["SS"].iloc[1]
    res = analyze(df, "time")
    assert res["anova"]["np2"] == pytest.approx(ss_eff / (ss_eff + ss_err), rel=1e-6)
    assert 0 < res["anova"]["ng2"] < res["anova"]["np2"]


def test_no_effect_not_significant(tmp_path):
    trials, sus = make_fake(tmp_path, seed=3, n=10, gaze_slowdown=1.0, maestro_slowdown=1.0)
    assert analyze(load(trials, sus), "time")["anova"]["p"] > 0.05


def test_assumption_checks_reported(tmp_path):
    trials, sus = make_fake(tmp_path, seed=4, n=10)
    res = analyze(load(trials, sus), "sus")
    assert set(res["normality"]) == {"hand", "maestro", "gaze"}
    assert "sphericity_p" in res and "friedman_p" in res


def test_output_files_written(tmp_path):
    trials, sus = make_fake(tmp_path, seed=5, n=10)
    out = tmp_path / "results"
    run(trials, sus, out)
    md = (out / "results.md").read_text(encoding="utf-8")
    assert "F(" in md and "η" in md and "Bonferroni" in md
    for f in ("fig_time.png", "fig_errors.png", "fig_sus.png"):
        assert (out / f).stat().st_size > 1000


def test_refuses_with_one_participant(tmp_path):
    trials, sus = make_fake(tmp_path, seed=6, n=1)
    with pytest.raises(SystemExit):
        run(trials, sus, tmp_path / "r")


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-q"]))


def test_simulated_data_is_labelled_everywhere(tmp_path):
    from analysis import anova
    from analysis.simulate import simulate
    conds, tasks = ["hand", "maestro", "gaze"], ["play_playlist", "set_volume", "add_song", "delete_undo"]
    trials, sus = tmp_path / "t.csv", tmp_path / "s.csv"
    trials.write_text("participant,condition,order,task,start_ts,end_ts,duration_s,errors,undo_count,success\n" + "".join(
        f"P01,{c},{i + 1},{k},0,{10 * (i + 1) + j},{10 * (i + 1) + j},0,0,1\n" for i, c in enumerate(conds) for j, k in enumerate(tasks)))
    sus.write_text("participant,condition," + ",".join(f"q{i}" for i in range(1, 11)) + "\n"
                   + "".join(f"P01,{c},4,2,4,2,4,2,4,2,4,2\n" for c in conds))
    tp, sp = simulate(trials, sus, tmp_path / "sim")
    assert all(p.read_text(encoding="utf-8").startswith("# SIMULATED") for p in (tp, sp))
    assert "P01," not in tp.read_text(encoding="utf-8")
    anova.run(tp, sp, tmp_path / "out")
    text = (tmp_path / "out" / "results.md").read_text(encoding="utf-8")
    assert text.startswith("# Maestro experiment: simulation study based on a pilot session") and "10 simulated participants (S01-S10) generated from one real pilot session" in text
    with pytest.raises(SystemExit):
        anova.run(tp, sp, anova.ROOT / "docs" / "experiment" / "results")
