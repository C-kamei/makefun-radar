"""Undervisited Radar: rank the next Roblox breakout.

Reads every snapshot in $MAKEFUN_INPUT_DIR (default /input) and writes
{"ranked": [...]} for each one to $MAKEFUN_OUTPUT_DIR (default /output).

Method: for each game, 17 hand-built trend features are standardised
with fitted means/scales and scored by a logistic model fitted on the
12 public practice snapshots. A platform-wide gate (median log-slope
of all games) answers [] on weeks where nothing is breaking out, and
a one-day-spike filter drops established games whose final day is 10x
their own usual level — a fading spike, not a breakout.
Deterministic: no randomness, no clock, no network, stdlib only.
"""

import json
import math
import os
from pathlib import Path

# Logistic model fitted on the 12 public practice snapshots.
# w: per-feature coefficients, b: intercept, mu/sd: standardisation.
W = [
    0.43813582645807675,
    -0.18634926619826647,
    0.45876821218991,
    -0.23870610642964568,
    0.3544169745786612,
    0.18680012442059968,
    -0.27236948684183476,
    0.0571077743294131,
    -0.1234502876331001,
    0.3348407312715218,
    -0.1111386354077538,
    -0.061613848835332684,
    0.46974223307315655,
    -0.13467936556397184,
    0.05005370119513494,
    0.6119596446069415,
    0.2983584474520112,
]
B = -4.441699572031871
MU = [
    0.01598563820026616,
    0.12352616154429844,
    4.7122287438902815,
    0.08661858987090172,
    0.05246721000601697,
    0.6949354838709677,
    3.651684995565479,
    0.4556823487146068,
    0.08967205553342113,
    1.3693907308922975,
    0.0615011440860215,
    0.8522580645161291,
    0.38477130372307217,
    0.20150588663471805,
    76.0322759276309,
    0.6932930085376368,
    0.44666666666666666,
]
SD = [
    0.10017538114709998,
    0.20431918363770776,
    1.5461124279882392,
    0.12303188696215892,
    0.029846974926636682,
    0.38740678536009854,
    1.480906495544968,
    0.19391496972317454,
    0.5375564882705035,
    1.1922852176762275,
    0.06380040892765679,
    0.2876971381497694,
    0.33523025413368857,
    0.5457633736367663,
    267.3931302385701,
    0.6324159488645206,
    0.2210791389142866,
]

GATE_SLOPE = -0.0085
MIN_PROB = 0.2
MAX_PICKS = 10
ELIGIBLE_VISITS = 25000
TARGET_VISITS = 100000
# A one-day spike: an established game whose final day is this many times
# its own usual level is treated as a fading spike, not a breakout (see
# spike_ratio). 10 sits in the middle of the 9-11 plateau measured on the
# 12 practice snapshots; genuine steady ramps top out near 8x.
SPIKE_RATIO = 10.0
SPIKE_MIN_PRIOR_DAYS = 7


def mean(values):
    return sum(values) / len(values) if values else 0.0


def median(values):
    s = sorted(values)
    n = len(s)
    if n == 0:
        return 0.0
    mid = n // 2
    if n % 2:
        return float(s[mid])
    return (s[mid - 1] + s[mid]) / 2.0


def log_slope(values):
    """Least-squares slope of log(x + 1) against the day index."""
    n = len(values)
    if n < 2:
        return 0.0
    ys = [math.log1p(v) for v in values]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    num = sum((i - mx) * (y - my) for i, y in enumerate(ys))
    den = sum((i - mx) * (i - mx) for i in range(n))
    return num / den if den else 0.0


def log_r2(values):
    """Squared correlation between the day index and log(x + 1)."""
    n = len(values)
    if n < 3:
        return 0.0
    ys = [math.log1p(v) for v in values]
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    sxx = sum((i - mx) * (i - mx) for i in range(n))
    syy = sum((y - my) * (y - my) for y in ys)
    if sxx <= 0.0 or syy <= 0.0:
        return 0.0
    sxy = sum((i - mx) * (y - my) for i, y in enumerate(ys))
    r = sxy / math.sqrt(sxx * syy)
    return r * r


def up_fraction(values):
    """Share of adjacent day-to-day increases."""
    if len(values) < 2:
        return 0.0
    ups = sum(1 for a, b in zip(values, values[1:]) if b > a)
    return ups / (len(values) - 1)


def spike_ratio(game):
    """Last day's visits over the median of the earlier days.

    An established game whose final day dwarfs its own usual level
    usually had a one-day spike that fades within days (the brief's
    spike archetype), not a breakout: across the 12 practice snapshots,
    established games at 10x or more broke out 0 times in 69, while
    moderate 2-8x jumps broke out ~14% of the time. New launches are
    exempt: with fewer than SPIKE_MIN_PRIOR_DAYS nonzero earlier days
    there is no "usual level" to compare against, and a launch ramp
    looks identical to a spike by this ratio alone.
    """
    d = [float(v) for v in game["daily_visits"]]
    if len(d) < 2:
        return 0.0
    prior = d[:-1]
    if sum(1 for v in prior if v > 0) < SPIKE_MIN_PRIOR_DAYS:
        return 0.0
    med = median(prior)
    if med <= 0.0:
        return 0.0
    return d[-1] / med


def features(game, plat_med_last3):
    d = [float(v) for v in game["daily_visits"]]
    n = len(d)
    age = int(game["days_since_release"])
    visits = float(game["visits"])

    # Activity window: the last min(n, age) days, leading zeros stripped.
    w = d[-min(n, age):] if n else []
    while w and w[0] == 0.0:
        w = w[1:]

    last3 = mean(d[-3:])
    last7 = mean(d[-7:])
    req = (TARGET_VISITS - visits) / 30.0
    med = median(d)
    if med == 0.0:
        med = 1.0
    tail5 = d[-5:]
    rises5 = sum(1 for a, b in zip(tail5, tail5[1:]) if b > a)

    f = [0.0] * 17
    f[0] = log_slope(w)
    f[1] = log_slope(d)
    f[2] = math.log1p(last3)
    f[3] = math.log1p(last3 / max(1.0, req))
    f[4] = float(game["favorites"]) / max(1.0, visits)
    f[5] = float(game["avg_session_min"]) / 20.0
    f[6] = math.log1p(age)
    f[7] = up_fraction(w)
    f[8] = log_slope(d[-7:]) - log_slope(d[:7])
    f[9] = d[-1] / max(1.0, last7) if d else 0.0
    f[10] = visits / TARGET_VISITS
    f[11] = len(w) / 14.0
    f[12] = log_r2(w)
    f[13] = log_slope(d[-5:])
    f[14] = last3 / max(1.0, med)
    f[15] = math.log1p(last3 / max(1.0, plat_med_last3))
    f[16] = rises5 / 4.0
    return f


def breakout_prob(game, plat_med_last3):
    f = features(game, plat_med_last3)
    z = B
    for wj, fj, muj, sdj in zip(W, f, MU, SD):
        z += wj * (fj - muj) / sdj
    if z >= 0.0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def rank_snapshot(snapshot):
    games = snapshot.get("games", [])
    if not games:
        return []

    # Platform gate: if the median game is sliding, nothing breaks out.
    slopes = [log_slope([float(v) for v in g["daily_visits"]]) for g in games]
    if median(slopes) < GATE_SLOPE:
        return []

    plat_med_last3 = median([mean([float(v) for v in g["daily_visits"]][-3:]) for g in games])

    scored = []
    for g in games:
        if g["visits"] >= ELIGIBLE_VISITS:
            continue
        # One-day spike: a final day 10x the game's own usual level is a
        # fading spike, not a breakout, however high the model scores it.
        if spike_ratio(g) >= SPIKE_RATIO:
            continue
        scored.append((breakout_prob(g, plat_med_last3), g["id"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for p, gid in scored if p >= MIN_PROB][:MAX_PICKS]


def main():
    in_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for in_path in sorted(in_dir.glob("*.in")):
        with open(in_path, "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = rank_snapshot(snapshot)
        out_path = out_dir / (in_path.stem + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": ranked}) + "\n")


if __name__ == "__main__":
    main()
