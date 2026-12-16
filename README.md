# goat-model

The model behind the Bank Shot video **"I Ran the GOAT Debate 10,000 Times. The Answer Flipped on One Number."**

It ranks every player in NBA and ABA history (5,417 players, through the 2025-26 season) under 10,000 different sets of weights, using a published method from decision science (SMAA-2).

## What's here

- `METHOD.md`: the full method, written before the model ran, including the five checks the model had to pass. One of them failed (Robert Horry reaches the top 50 in 6.5% of runs) and was left unpatched.
- `model.py`, `extra.py`, `all_ranks.py`, `prep_data.py`: the code.
- `results/`: every number used in the video.
  - `main_summary.csv`: the top 20, with first-place share, average, best and worst finish
  - `all_players.csv`: all 5,417 players
  - `longevity_cap.csv`: the "best K seasons" test (exploratory: added after seeing the main result)
  - `robustness.csv`, `beliefs.csv`, `splits_first_place_pct.csv`: the stress tests
  - `checks.txt`, `extra.txt`: the pre-registered checks and their outcomes
  - `model_vs_published_lists.csv`: comparison with ESPN (2020, 2022) and Bleacher Report (2025)

## Headline results

- All seasons counted: LeBron James first in 95.4% of runs, Michael Jordan 4.5%, Bill Russell 0.1%.
- Only each player's best 8 seasons counted: Jordan first in 92.8%.
- The two cross between 11 and 12 seasons.

## Data

The raw data is not in this repository. Stats come from Basketball-Reference, mostly through the public mirror [sumitrodatta/bball-reference-datasets](https://github.com/sumitrodatta/bball-reference-datasets) (commit 2193619), plus playoff and 2025-26 award pages read directly. `prep_data.py` shows how the inputs were built.

## Limits

Box-score stats only. Steals and blocks were not recorded before 1973-74, which mostly hurts defensive players of that era, Bill Russell above all. No college, international play, injuries or leadership. See `METHOD.md` for the full list.
