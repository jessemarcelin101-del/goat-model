"""Save every player's result from the main run (seed 23), not just the top 60. Run: python3 -I all_ranks.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import model as M

D = M.load()
draws, ranks = M.simulate(D)
full = M.summary(D, ranks, top=D["P"]).round(2)
saved = pd.read_csv(os.path.join(M.RES, "main_summary.csv"))
assert (full.head(len(saved)).player_id.values == saved.player_id.values).all(), "does not reproduce the saved main result"
assert (full.head(len(saved)).first_pct.round(2).values == saved.first_pct.values).all()
full.insert(0, "rank_by_avg", range(1, len(full) + 1))
full.to_csv(os.path.join(M.RES, "all_players.csv"), index=False)
print("saved", len(full), "players")
