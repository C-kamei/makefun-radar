# Undervisited Radar — rank the next Roblox breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/C-kamei/makefun-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/C-kamei/makefun-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A single `main.py` (Python 3.13, standard library only) for the
[Undervisited Radar](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
bounty on make.fun.

It reads each snapshot from `$MAKEFUN_INPUT_DIR` and writes a ranked
shortlist of the games under 25,000 visits most likely to pass 100,000
visits within 30 days to `$MAKEFUN_OUTPUT_DIR`.

## Method

- **17 trend features per game** — log-visit slope (whole window and
  activity window), recent momentum, favorites share, session length,
  rise consistency (R², up-fraction), last-day level vs. the platform
  median, and more — standardised with fitted means/scales and scored
  by a logistic model fitted on the 12 public practice snapshots.
- **Platform gate.** When the median game's log-slope is below
  −0.0085, the whole platform is sliding and the answer is an empty
  list — this is what passes the weeks where nothing broke out.
- **One-day-spike filter (round 2).** An established game whose final
  day is 10× its own usual level (median of its earlier days) is
  dropped, however high the model scores it. The brief's spike
  archetype — one day's spike that fades within days — fooled the
  model: its huge last-3-days level inflated the momentum features.
  Measured on the 12 practice snapshots, established games at ≥10×
  broke out 0 times in 69, while moderate 2–8× jumps broke out ~14%
  of the time. The 10× cut sits in the middle of a flat 9–11 plateau
  (identical dev scores), safely above genuine steady ramps, which top
  out near 8×. New launches are exempt: with fewer than 7 nonzero
  earlier days there is no "usual level", and a launch ramp is
  indistinguishable from a spike by this ratio alone.
- **Threshold.** Games with breakout probability ≥ 0.2 are listed,
  best first, at most 10. A tau sweep (0.15 / 0.2 / 0.25 / 0.3) and
  week-type-adaptive thresholds were measured and did not beat the
  flat 0.2; a full refit of the logistic weights (18 features,
  spike indicator included) reached 80/96 in-sample but tied the
  spike filter at 72/96 under leave-one-case-out cross-validation,
  so the original fitted weights were kept.

Deterministic: no randomness, no clock, no network.

## Dev results (`grade-local`, process driver)

| case | DCG | pass (bar 0.4) |
|------|-----|----------------|
| ex1  | 1.000 | ✅ |
| p01 (quiet)  | 0.000 | ❌ |
| p02 (quiet)  | 0.613 | ✅ |
| p03 (quiet)  | 0.469 | ✅ |
| p04 (normal) | 0.384 | ❌ |
| p05 (normal) | 0.339 | ❌ |
| p06 (normal) | 0.577 | ✅ |
| p07 (viral)  | 0.537 | ✅ |
| p08 (viral)  | 0.927 | ✅ |
| p09 (viral)  | 0.479 | ✅ |
| p10–p12 (no breakout) | 1.000 | ✅ |

**Total: 76/100 (10 of 13 tests), up from 68/100 (9 of 13) in round 1.**
The spike filter flips p07 (0.391 → 0.537) and lifts p04 (0.321 →
0.384), p05 (0.303 → 0.339) and p06 (0.532 → 0.577) without hurting
any passing case. p01's breakouts sit at ranks 11 and 27 and p04/p05
each hide one breakout the snapshot cannot show (flat games that only
start rising afterwards, per the brief), so those three stay missed.

## Run it

```sh
MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

Grade locally from the unpacked kit (the committed tree is graded;
use `--worktree` to grade uncommitted files):

```sh
node cli/makefun.mjs grade-local --kit . --bot <repo> --driver process --worktree
```
