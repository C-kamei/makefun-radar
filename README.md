# Undervisited Radar — rank the next Roblox breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/C-kamei/makefun-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/C-kamei/makefun-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A single `main.py` (Python 3.13, standard library only) for the
[Undervisited Radar](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
bounty on make.fun.

It reads each snapshot from `$MAKEFUN_INPUT_DIR` and writes a ranked
shortlist of the games under 25,000 visits most likely to pass 100,000
visits within 30 days to `$MAKEFUN_OUTPUT_DIR`. Each game gets 17 trend
features (log-visit slope, recent momentum, favorites share, session
length, rise consistency and more), scored by a logistic model fitted
on the 12 public practice snapshots. A platform-wide gate — the median
game's log-slope — answers with an empty list on weeks where nothing
is breaking out. Deterministic: no randomness, no clock, no network.
