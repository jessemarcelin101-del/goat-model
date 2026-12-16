# Bank Shot EP10: the GOAT model. Method, written before any result

Written Dec. 16, 2026, before the model was run. Nothing below was changed after seeing who wins.
Any change made later is listed at the bottom under "Changes after the first run", with the reason.

What I knew when writing this: general basketball knowledge (who leads career Win Shares, who has
the most rings, and so on). I had not computed any score, rank or share from this model.

## Question

Who is the greatest NBA player of all time, and how much does the answer depend on what you value?

We do not pick one formula. We run the ranking 10,000 times. Each run draws a different set of
weights and settings from the ranges below, ranks every player, and records the order.
The result for a player is the share of the 10,000 runs in which he finishes first, top 3, and so on.

That share is not "the chance he is the GOAT". It is the share of reasonable ways of valuing a
career under which this model puts him first.

## Method family

Stochastic Multicriteria Acceptability Analysis (SMAA-2): score every option on several criteria,
draw the weights at random many times instead of fixing them, and report how often each option
takes each rank ("rank acceptability"), the typical weights under which each option wins
("central weights"), and how often one option beats another ("pairwise winning").
Sources to be checked before they are cited anywhere: Lahdelma, Hokkanen & Salminen (1998);
Lahdelma & Salminen (2001); Tervonen & Lahdelma (2007).

## Players and data

- Every player in Basketball-Reference's NBA/BAA records, 1946-47 through 2025-26 (completed
  seasons only; the 2026-27 season in progress is left out). Active players are ranked on their
  careers so far.
- ABA seasons (1967-68 to 1975-76) count in a random half of the runs (coin flip per run).
- No hand-picked list of candidates. Everyone is ranked in every run.
- Regular-season stats, awards and team tables: the public CSV mirror of Basketball-Reference
  (github.com/sumitrodatta/bball-reference-datasets, commit 2193619, Dec. 1, 2026).
- Playoff stats, playoff series results and 2025-26 awards: Basketball-Reference pages, read
  directly. Mirror numbers are spot-checked against Basketball-Reference pages.
- Not in the data, so not counted: the NBL (George Mikan's first two pro seasons), college,
  the Olympics, anything off the court.

## Two judges

Each run blends two independent box-score ratings of a season. Blend ω is drawn from 0 to 1
(0 = only judge B, 1 = only judge A).

- Judge A: Win Shares (WS).
- Judge B: PER value added: (PER − 11) × minutes / 67 (John Hollinger's "value added", with one
  flat replacement level of 11 instead of a different one per position).
- A season below zero counts as zero for both judges (a bad year cannot erase a good one).
- Before 1951-52 minutes were not recorded, so PER does not exist. For those seasons judge B
  takes judge A's opinion: value added = Win Shares × k, where k is the ratio of total value
  added to total Win Shares over all players in 1951-52 to 1955-56. The same rule (with the
  playoff totals of 1952 to 1956) is used for playoffs before 1952.
- BPM and VORP are not used in the main model: they do not exist before 1973-74 (no steals or
  blocks recorded), so they cannot see Russell, most of Wilt, or the first half of Kareem.

## Fixed adjustments

- Regular-season values are scaled to an 82-game schedule: value × 82 / (median games played by
  teams in that league that season).

## Five criteria

Every piece below is computed for each judge, divided by the all-time leader of that piece
in that run (so the leader has 1.0), blended, and divided by the leader again.

1. **Peak.** Average of the player's best N regular seasons, N drawn from {3, 5, 7}.
   A player with fewer than N seasons is averaged over N anyway (missing seasons are zeros).
2. **Career.** Sum of all regular-season values.
3. **Playoffs.** Blend α (0 to 1) of
   - volume: sum of playoff values, each postseason multiplied by (16 / playoff wins of that
     year's champion)^ν, with ν drawn from 0 to 1 (0 = raw totals, 1 = every title run counts
     as today's 16 wins); and
   - rate: playoff Win Shares per 48 minutes above .100 (judge A) and playoff PER above 15
     (judge B), minutes-weighted over the career, zero if negative. Needs at least 2,000 recorded
     playoff minutes. A player with postseasons before 1952 (no minutes recorded) needs 1,000,
     and his rate comes from the postseasons that have minutes.
4. **Winning.** Championship credit: for each title, the player's share of his team's playoff
   Win Shares in that run (negative values counted as zero), so one title is split among the
   roster. Finals losses earn the same share × f, with f drawn from 0 to 0.5. A Finals loss never
   counts against a player in the main model. Win Shares only (it is the rating built to split
   team wins among players).
5. **Honors.** Blend η (0 to 1) of MVP award shares (votes won ÷ votes possible, 1955-56 on) and
   All-NBA/All-BAA First Team selections (1946-47 on). ABA MVP shares and All-ABA First Teams
   count in the runs where the ABA counts. Not used, because they started too late to be fair to
   early players: Finals MVP (1969), All-Defense (1969), Defensive Player of the Year (1983),
   All-NBA Third Team (1989).

## One era dial

γ is drawn from 0 to 1. Every season's value (regular season, playoffs, title credit, MVP share,
All-NBA selection) is multiplied by (ln(teams in that league that season) / ln 30)^γ.

- γ = 0: every season counts the same, whatever the era.
- γ = 1: a season in an 8-team league counts 61% of a season in a 30-team league; 17 teams, 83%;
  23 teams, 92%; 27 teams, 97%.
- For the playoff rate, the era factor multiplies each postseason's amount above average.

The number of teams is a rough stand-in for how deep the competition was. It is not a measure of
talent. The dial exists because fans disagree on this, and the results are reported by dial setting.

## Weights

Five weights that add to 100%, drawn uniformly, each between 5% and 50% (draw from the flat
Dirichlet, redraw if any weight is outside the limits). Every category counts for something;
none is more than half the model.

Score in a run = Σ weight × criterion score. Players are ranked by score.

## Runs

- 10,000 runs, random seed 23. A second set of 10,000 with seed 6 checks stability.
- With 10,000 runs, a reported share is accurate to about ±1 percentage point (95%).

## What gets reported

- For each player: share of runs ranked 1st, top 3, top 5, top 10; average rank; best and worst rank.
- Head to head: share of runs in which A ranks above B, for the top contenders.
- "What you have to believe": the average weights and settings in the runs each contender wins,
  next to the average over all runs.
- Splits: results by era dial (low, middle, high third), by judge blend, by ABA on/off.

## Checks decided in advance

Sanity checks (the model is reported even if it fails one; a failure is stated in the video):
1. At least 7 of the model's top 10 by average rank appear in the top 10 of at least one major
   published all-time ranking (lists to be collected and cited before comparing).
2. Players with many rings as role players do not rank near the top: Robert Horry (7 titles)
   never ranks in the top 50 in any run.
3. Code check: a player who is ahead of another on every piece in a run ranks ahead in that run.
4. Second seed: every first-place share within 1.5 points of the first seed.
5. Known values reproduce from the data: Michael Jordan 6 titles and 214.0 career Win Shares;
   Bill Russell 11 titles; Robert Horry 7 titles.

Robustness runs (each 10,000 runs, same seed, one thing changed):
- R1: weights from 0% to 100% (no limits).
- R2: rank scoring instead of divide-by-leader (leader 1.00, second 0.99, ... zero from 101st).
- R3: modern players only (seasons 1973-74 on), adding VORP as a third judge with equal say.
- R4: harsher era dial (γ from 0 to 2).
- R5: Finals losses count against a player (f from −0.5 to 0).

## Simple models run for the story (reported exactly as they come out)

Each is one stat, no weights: v0.1 titles; v0.2 career points; v0.3 points per game (minimum 400
games); v0.4 MVP awards; v0.5 career Win Shares; v0.6 Win Shares per 48 minutes and PER with and
without a minutes minimum; v0.7 VORP (only exists from 1973-74); v0.8 the five criteria at equal
weights and middle settings. v1.0 is the 10,000 runs.

## Known limits (to be said in the video)

- Box-score ratings see defense poorly, and before 1973-74 there are no steals or blocks at all.
- Team count is a crude stand-in for era strength.
- Win Shares depend on team results; PER rewards volume. Two imperfect judges, not one perfect one.
- Awards are votes. Players voted for MVP until 1979-80; media after.
- No leadership, clutch reputation, rule changes, injuries, or "what if he had not retired".
- Active players are scored on careers so far.

## Changes after the first run

No rule above was changed. This is the full record of what happened after the first run.

1. **The first run was thrown away because of a code bug.** Eleven rows (the 1954-55 Baltimore Bullets, who folded after 14 games) have a blank Win Shares cell. The blank broke the divide-by-the-leader step, so Peak and Career were on a scale about 100 times larger than the other three criteria. Fix: a blank Win Shares cell counts as zero. Two guards were added: the data load stops on any blank number, and every run stops unless all five criteria are on a 0-to-1 scale with a leader at 1.0. The second run is the result.
2. **Check 5 tolerance.** Season Win Shares in the data are rounded to 0.1, so Jordan's career sum is 213.9 against Basketball-Reference's 214.0. The check allows a difference of 0.2.
3. **Details the method left open, decided while coding and before any result:** the R3 judge weights are three random shares that sum to one, and R3 uses Box Plus/Minus above zero for the playoff rate. Tiebreaker games are left out because Basketball-Reference leaves them out of playoff statistics. The 1954 round robin was added by hand.

4. **Citations.** The 1998 and 2001 papers were checked and are cited. Tervonen & Lahdelma (2007) was not checked and is not cited anywhere.
5. **A data quirk found later and left as it is.** The team table still lists the 1954-55 Baltimore Bullets, who folded after 14 games, so that season counts as a 9-team league in the era dial, not 8. At the strongest dial setting that one season is weighted 65% instead of 61%.
6. **The full table.** `all_ranks.py` reruns the main 10,000 runs and saves every player's result to `results/all_players.csv`. It stops if the rerun does not match the saved top 60.

### Check results

| Check | Result |
|---|---|
| 1. At least 7 of the model's top 10 are in a published top 10 | **Pass**: 8 of 10 (not Kevin Durant or Karl Malone). Lists: ESPN 2020, ESPN 2022, Bleacher Report 2025. |
| 2. Robert Horry never in the top 50 | **Fail**: top 50 in 6.55% of runs, best finish 21st. It happens when Winning carries 30% or more of the weight (72% of runs when it carries 45-50%). Nothing was changed to make it pass. |
| 3. Ahead on every criterion means ahead overall | Pass |
| 4. Second seed within 1.5 points | Pass (largest gap 0.05 points) |
| 5. Known values reproduce | Pass |

### Exploratory run added after the main result was seen (E1)

The main result raised an obvious question: four of the five criteria are running totals, so is the result only about career length? E1 counts just each player's best K seasons in every running total (Career, playoff volume, Winning, Honors), for K from 8 to 20. Peak and the playoff rate are unchanged. This run was not planned in advance, so it is exploration and is labeled that way wherever it is reported. Code: the `cap` option in `model.py`, run from `extra.py`; results in `results/longevity_cap.csv`.

E1 first-place shares (10,000 runs each, same seed):

| Best seasons counted | Michael Jordan | LeBron James |
|---|---|---|
| 8 | 92.8% | 7.0% |
| 9 | 84.5% | 15.5% |
| 10 | 75.5% | 24.4% |
| 11 | 58.5% | 41.4% |
| 12 | 37.0% | 62.8% |
| 13 | 22.5% | 77.3% |
| 14 | 15.9% | 83.9% |
| 15 | 11.9% | 88.0% |
| 16 | 9.6% | 90.3% |
| 18 | 6.7% | 93.2% |
| 20 | 5.4% | 94.5% |
| all (main model) | 4.5% | 95.4% |

The lead changes between 11 and 12 seasons. Kareem Abdul-Jabbar is third by average rank at every setting.
