# Maestro experiment: simulation study based on a pilot session

**Data.** 10 simulated participants (S01-S10) generated from one real pilot session (P01), seed 2026. From the pilot: typical time per method and task, success and error rates per method, questionnaire answers. Assumed, not measured: spread between people (SD 0.25 of log time), between trials (SD 0.3 of log time), and of each SUS answer (SD 0.8). It demonstrates the analysis. Differences between methods repeat the pilot and say nothing about users in general.

One-way repeated-measures ANOVA, within-subjects factor *input method* (3 levels), n = 9 simulated participants, α = 0.05.
Protocol: [protocol.md](../protocol.md).

> Note: the time analysis uses 9 of the simulated participants; the others completed no task with one of the methods.

## Task completion time (s)

*mean time of the successful tasks per participant and method.*

| Method | Mean | SD | 95 % CI | Shapiro–Wilk |
|---|---|---|---|---|
| Hand poses | 41.44 | 21.45 | [24.95, 57.93] | p = .950 |
| Maestro ($1) | 20.19 | 6.04 | [15.55, 24.84] | p = .595 |
| Gaze + 👍 | 19.76 | 7.56 | [13.95, 25.57] | p = .413 |

Mauchly's test of sphericity: W = 0.654, p = .226 → assumption met.

| Source | df | F | p | ηp² | ηG² |
|---|---|---|---|---|---|
| Input method | 2, 16 | 8.80 | p = .003 | 0.524 | 0.384 |

Pairwise comparisons (paired t-tests, Bonferroni):

| Pair | t | p (Bonferroni) | Hedges' g |
|---|---|---|---|
| Gaze + 👍 vs Hand poses | -3.29 | p = .033 | -1.28 |
| Gaze + 👍 vs Maestro ($1) | -0.11 | p = 1.000 | -0.06 |
| Hand poses vs Maestro ($1) | 3.10 | p = .044 | 1.28 |

Friedman test (non-parametric check): χ²(2) = 6.22, p = .045

**Simulated result.** The input method had a significant effect on task completion time, F(2, 16) = 8.80, p = .003, ηp² = 0.52. Bonferroni-corrected pairwise tests: Gaze + 👍 vs Hand poses (p = .033, g = -1.28); Hand poses vs Maestro ($1) (p = .044, g = 1.28).

![Task completion time (s)](fig_time.png)

## Errors

*corrections (✊/Z back, undo) and experimenter-marked errors, summed over the 4 tasks.*

| Method | Mean | SD | 95 % CI | Shapiro–Wilk |
|---|---|---|---|---|
| Hand poses | 0.70 | 1.25 | [-0.20, 1.60] | p < .001 |
| Maestro ($1) | 0.60 | 0.70 | [0.10, 1.10] | p = .008 |
| Gaze + 👍 | 0.40 | 0.70 | [-0.10, 0.90] | p < .001 |

Mauchly's test of sphericity: W = 0.538, p = .083 → assumption met.

| Source | df | F | p | ηp² | ηG² |
|---|---|---|---|---|---|
| Input method | 2, 18 | 0.26 | p = .774 | 0.028 | 0.020 |

Pairwise comparisons (paired t-tests, Bonferroni):

| Pair | t | p (Bonferroni) | Hedges' g |
|---|---|---|---|
| Gaze + 👍 vs Hand poses | -0.58 | p = 1.000 | -0.28 |
| Gaze + 👍 vs Maestro ($1) | -0.80 | p = 1.000 | -0.27 |
| Hand poses vs Maestro ($1) | 0.22 | p = 1.000 | 0.09 |

Friedman test (non-parametric check): χ²(2) = 0.58, p = .747 — normality was violated for at least one method, so this result is reported alongside the ANOVA.

**Simulated result.** The input method did not have a significant effect on errors, F(2, 18) = 0.26, p = .774, ηp² = 0.03.

![Errors](fig_errors.png)

## SUS score (0-100)

*System Usability Scale after each method.*

| Method | Mean | SD | 95 % CI | Shapiro–Wilk |
|---|---|---|---|---|
| Hand poses | 42.50 | 4.25 | [39.46, 45.54] | p = .066 |
| Maestro ($1) | 50.75 | 3.13 | [48.51, 52.99] | p = .005 |
| Gaze + 👍 | 84.25 | 5.66 | [80.20, 88.30] | p = .453 |

Mauchly's test of sphericity: W = 0.932, p = .755 → assumption met.

| Source | df | F | p | ηp² | ηG² |
|---|---|---|---|---|---|
| Input method | 2, 18 | 256.63 | p < .001 | 0.966 | 0.948 |

Pairwise comparisons (paired t-tests, Bonferroni):

| Pair | t | p (Bonferroni) | Hedges' g |
|---|---|---|---|
| Gaze + 👍 vs Hand poses | 23.86 | p < .001 | 7.99 |
| Gaze + 👍 vs Maestro ($1) | 15.37 | p < .001 | 7.02 |
| Hand poses vs Maestro ($1) | -4.34 | p = .006 | -2.12 |

Friedman test (non-parametric check): χ²(2) = 19.54, p < .001 — normality was violated for at least one method, so this result is reported alongside the ANOVA.

**Simulated result.** The input method had a significant effect on the SUS score, F(2, 18) = 256.63, p < .001, ηp² = 0.97. Bonferroni-corrected pairwise tests: Gaze + 👍 vs Hand poses (p < .001, g = 7.99); Gaze + 👍 vs Maestro ($1) (p < .001, g = 7.02); Hand poses vs Maestro ($1) (p = .006, g = -2.12).

![SUS score (0-100)](fig_sus.png)

## Task success

| Method | Tasks completed |
|---|---|
| Hand poses | 60 % |
| Maestro ($1) | 72 % |
| Gaze + 👍 | 82 % |
