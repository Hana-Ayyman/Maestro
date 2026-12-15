# Experiment analysis (repeated-measures ANOVA)

Phase IV rubric item **Writing results of the Experiments using Anova**. Protocol:
[`docs/experiment/protocol.md`](../docs/experiment/protocol.md).

```
# after the sessions: export the data the backend collected
curl -o data/experiments/trials.csv http://127.0.0.1:8000/experiments/trials.csv
curl -o data/experiments/sus.csv    http://127.0.0.1:8000/experiments/sus.csv

python analysis/anova.py --trials data/experiments/trials.csv --sus data/experiments/sus.csv
# -> docs/experiment/results/results.md, fig_time.png, fig_errors.png, fig_sus.png
python analysis/test_anova.py        # 9 offline tests
```

Per dependent variable (time, errors, SUS): descriptives with 95 % CI, Shapiro–Wilk,
Mauchly's sphericity (Greenhouse–Geisser when violated), one-way RM-ANOVA with partial and
generalized η², Bonferroni pairwise t-tests with Hedges' g, and the Friedman test.

`make_fake_data.py` makes **fake** CSVs (first line `# FAKE`) only to try the script;
`anova.py` refuses them unless `--allow-fake` is given, and marks such a report as FAKE.
The report in `docs/experiment/results/` must come from the real sessions.
