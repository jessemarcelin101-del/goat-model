"""Follow-up on the main run, plus one exploratory run added AFTER the main result was seen (E1).

Run:  python3 -I extra.py     -> results/extra.txt, results/rank_hist.csv, results/longevity_cap.csv
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script folder from the path
import model as M  # noqa: E402

pd.set_option("display.width", 250)
RES = M.RES
out = []


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    out.append(line)


D = M.load()
draws, ranks = M.simulate(D, seed=23, check=False)
d = pd.DataFrame(draws, columns=M.PARAMS)
saved = pd.read_csv(os.path.join(RES, "main_summary.csv"))
now = M.summary(D, ranks)
assert (now.player_id.head(25) == saved.player_id.head(25)).all() and \
    np.allclose(now.first_pct.round(2), saved.first_pct), "the cap option changed the main result"
say("main result reproduced exactly with the cap option switched off")
# self-check of the cap code: a cap larger than any career must give the uncapped ranking
r99 = M.simulate(D, n=200, seed=23, check=False, cap=99)[1]
assert (np.argsort(r99, axis=1)[:, :100] == np.argsort(ranks[:200], axis=1)[:, :100]).all(), "cap=99 differs from no cap"
say("cap self-check passed (a cap of 99 seasons reproduces the uncapped top 100 in 200 runs)")

# ---- sanity check 2 failed: when does Robert Horry reach the top 50?
h = ranks[:, M.col(D, "horryro01")]
say(f"\nHORRY top 50 in {np.mean(h <= 50) * 100:.2f}% of runs, top 30 in {np.mean(h <= 30) * 100:.2f}%, "
    f"best {h.min()}, median {int(np.median(h))}, worst {h.max()}")
say("  smallest winning weight with him in the top 50:", round(d.w_winning[h <= 50].min(), 3))
say("  mean settings when he is in the top 50:", d[h <= 50].mean().round(3).to_dict())
say("  his best run:", d.iloc[h.argmin()].round(3).to_dict())
for lo, hi in ((0.05, 0.30), (0.30, 0.40), (0.40, 0.45), (0.45, 0.50)):
    m = d.w_winning.between(lo, hi).to_numpy()
    say(f"  winning weight {lo:.2f}-{hi:.2f}: {m.sum()} runs, Horry top 50 in {np.mean(h[m] <= 50) * 100:.1f}%, "
        f"his average rank {h[m].mean():.0f}")
m = (d.w_winning >= 0.45).to_numpy()
say("  top 25 by average rank when the winning weight is 45-50%:",
    ", ".join(f"{n} {r:.1f}" for n, r in M.summary(D, ranks[m], 25)[["player", "avg_rank"]].itertuples(index=False)))

# ---- who ever wins, and what the rare winners need
first = ranks == 1
say("\nEVER FIRST:", {D["names"][p]: int(first[:, p].sum()) for p in np.where(first.any(0))[0]})
m = first[:, M.col(D, "russebi01")]
say(f"RUSSELL first in {m.sum()} runs; settings in those runs (min / mean / max):")
say(d[m].agg(["min", "mean", "max"]).round(3).T.to_string())

mj = pd.Series(first[:, M.col(D, "jordami01")])
fl = pd.cut(d.finals_loss_credit, [0, .1, .2, .3, .4, .5])
ww = pd.cut(d.w_winning, [.05, .15, .25, .35, .5])
say("\nJORDAN first-place % by Finals-loss credit (rows) and winning weight (columns)")
say((pd.crosstab(fl, ww, values=mj, aggfunc="mean") * 100).round(1).to_string())
say("runs in each cell")
say(pd.crosstab(fl, ww).to_string())
pw = pd.cut(d.w_peak + d.w_winning, [.1, .3, .4, .5, .6, .7, 1.0])
say("JORDAN first-place % by Finals-loss credit (rows) and peak + winning weight (columns)")
say((pd.crosstab(fl, pw, values=mj, aggfunc="mean") * 100).round(1).to_string())
vol = pd.cut(d.playoff_volume, [0, 1 / 3, 2 / 3, 1])
say("JORDAN first-place % by Finals-loss credit (rows) and playoff volume share (columns)")
say((pd.crosstab(fl, vol, values=mj, aggfunc="mean") * 100).round(1).to_string())
for name, rule in (("winning >= 30% and Finals-loss credit <= 0.10", (d.w_winning >= .30) & (d.finals_loss_credit <= .10)),
                   ("peak + winning >= 60% and Finals-loss credit <= 0.10",
                    (d.w_peak + d.w_winning >= .60) & (d.finals_loss_credit <= .10)),
                   ("career <= 10% and Finals-loss credit <= 0.10", (d.w_career <= .10) & (d.finals_loss_credit <= .10)),
                   ("career >= 20%", d.w_career >= .20)):
    say(f"  rule [{name}]: {int(rule.sum())} runs, Jordan first in {mj[rule].mean() * 100:.1f}%, "
        f"holds {mj[rule].sum() / mj.sum() * 100:.0f}% of his wins")

# ---- how stable each rank is
say("\nSPREAD of the top 30 (average, best, worst)")
say(now.head(30)[["player", "avg_rank", "best_rank", "worst_rank", "top10_pct"]].round(2).to_string())
for k in (1, 3, 5, 10):
    ever = np.where((ranks <= k).any(0))[0]
    say(f"players who are ever in the top {k}: {len(ever)}" + (": " + ", ".join(D["names"][ever]) if k <= 5 else ""))
say("never outside the top 10:", ", ".join(D["names"][np.where(ranks.max(0) <= 10)[0]]))
top20 = [M.col(D, i) for i in now.player_id.head(20)]
pd.DataFrame({D["names"][p]: np.bincount(ranks[:, p].astype(int), minlength=42)[1:41] for p in top20},
             index=pd.RangeIndex(1, 41, name="rank")).to_csv(os.path.join(RES, "rank_hist.csv"))

# ---- every first-place finisher in each robustness run (robustness.csv keeps only the top 15 by average rank)
say("\nFIRST-PLACE SHARES IN THE ROBUSTNESS RUNS (%)")
for name, kw in [("R1 weights 0-100%", dict(w_lo=0.0, w_hi=1.0)), ("R2 rank scoring", dict(scoring="rank")),
                 ("R4 harsher era dial (0-2)", dict(g_max=2.0)), ("R5 finals losses count against", dict(f_lo=-0.5, f_hi=0.0))]:
    r = M.simulate(D, seed=23, check=False, **kw)[1]
    w = (r == 1).mean(0) * 100
    say(f"  {name}: " + ", ".join(f"{D['names'][p]} {w[p]:.2f}" for p in np.argsort(-w) if w[p] > 0))
    if name.startswith("R1"):
        hh = r[:, M.col(D, "horryro01")]
        say(f"     Horry in R1: top 50 in {np.mean(hh <= 50) * 100:.1f}%, best {hh.min()}")

# ---- E1, exploratory: count only each player's best K seasons in every running total
say("\nE1 (EXPLORATORY, added after the main result): only each player's best K seasons count")
rows = []
lj, mj_ = M.col(D, "jamesle01"), M.col(D, "jordami01")
for K in (8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20):
    sc = M.criteria(D, 5, (0.5, 0.5), 0.5, 0.5, 0.5, 0.25, 0.5, True, cap=K)  # middle settings
    say(f"  K={K:>2} middle-settings scores ({', '.join(M.CRITERIA)}): LeBron {sc[lj].round(2).tolist()}  Jordan {sc[mj_].round(2).tolist()}")
    s = M.summary(D, M.simulate(D, seed=23, check=False, cap=K)[1], 15)
    rows.append(s.assign(best_seasons_counted=K))
    say(f"  K={K:>2}: " + ", ".join(f"{n} {p:.1f}%" for n, p in s[s.first_pct > 0][["player", "first_pct"]]
                                     .sort_values("first_pct", ascending=False).itertuples(index=False))
        + " | top 10 by average rank: " + ", ".join(s.player.head(10)))
pd.concat(rows).round(2).to_csv(os.path.join(RES, "longevity_cap.csv"), index=False)

open(os.path.join(RES, "extra.txt"), "w").write("\n".join(out) + "\n")
