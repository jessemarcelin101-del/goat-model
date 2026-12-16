"""Bank Shot EP10 GOAT model. The rules are in METHOD.md; this file only implements them.

Run:  python3 -I model.py            (main run, second seed, robustness runs, simple models)
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MIRROR = os.path.join(HERE, "data", "bref_mirror", "Data")
DER = os.path.join(HERE, "data", "derived")
RES = os.path.join(HERE, "results")
LAST = 2026  # last completed season
CRITERIA = ["peak", "career", "playoffs", "winning", "honors"]
PARAMS = ["w_peak", "w_career", "w_playoffs", "w_winning", "w_honors",
          "peak_seasons", "judge_ws", "era_dial", "playoff_length_dial", "playoff_volume",
          "finals_loss_credit", "honors_mvp", "aba_counts"]


def _va(per, mp):
    """Hollinger value added with a flat replacement level of 11, floored at zero."""
    return ((per - 11.0) * mp / 67.0).clip(lower=0)


def _judges(df, k=None, lo=1952, hi=1956):
    """Add floored Win Shares (ws0) and PER value added (va). Seasons without minutes take WS x k."""
    df = df.copy()
    df["ws0"] = df.ws.fillna(0).clip(lower=0)  # a blank Win Shares cell (no minutes played) is zero
    has_mp = df.mp.notna()
    assert df.loc[~has_mp, "season"].max() <= 1951, "missing minutes after 1951"
    df["va"] = np.where(has_mp, _va(df.per.fillna(11.0), df.mp.fillna(0)), np.nan)
    if k is None:
        ref = df[has_mp & df.season.between(lo, hi)]
        k = ref.va.sum() / ref.ws0.sum()
    df.loc[~has_mp, "va"] = df.loc[~has_mp, "ws0"] * k
    return df, k


def load(first_season=1947):
    """Build every array the simulation needs. first_season=1974 gives the modern-only data (R3)."""
    ts = pd.read_csv(os.path.join(MIRROR, "Team Summaries.csv"))
    ts = ts[(ts.team != "League Average") & (ts.season <= LAST)].assign(gp=lambda d: d.w + d.l)
    lgs = ts.groupby(["season", "lg"], as_index=False).agg(n_teams=("team", "size"), games=("gp", "median"))
    lgs["L"] = np.log(np.log(lgs.n_teams) / np.log(30))  # era factor = exp(dial * L)

    adv = pd.read_csv(os.path.join(MIRROR, "Advanced.csv"))
    adv = adv[adv.season <= LAST].assign(tot=lambda d: d.team.str.contains("TM"))
    # traded players: keep the season-total row
    adv = adv.sort_values("tot", ascending=False).drop_duplicates(["season", "lg", "player_id"])
    adv, k_reg = _judges(adv)
    adv = adv.merge(lgs, on=["season", "lg"], validate="m:1")
    for c in ("ws0", "va"):
        adv[c] = adv[c] * 82.0 / adv.games
    adv["vorp0"] = adv.vorp.fillna(0).clip(lower=0) * 82.0 / adv.games

    po = pd.read_csv(os.path.join(DER, "playoffs_advanced.csv"))
    po, k_po = _judges(po)
    teams = pd.read_csv(os.path.join(DER, "playoff_teams.csv"))
    champ_wins = teams[teams.champion].rename(columns={"wins": "champ_wins"})[["season", "lg", "champ_wins"]]
    po = po.merge(lgs, on=["season", "lg"], validate="m:1").merge(champ_wins, on=["season", "lg"], validate="m:1")
    po = po.merge(teams[["season", "lg", "team", "champion", "finalist"]], on=["season", "lg", "team"], validate="m:1")
    po["share"] = (po.ws0 / po.groupby(["season", "lg", "team"]).ws0.transform("sum")).fillna(0)
    po["vorp0"] = po.vorp.fillna(0).clip(lower=0)

    aw = pd.read_csv(os.path.join(MIRROR, "Player Award Shares.csv"))
    aw = pd.concat([aw[aw.award.isin(["nba mvp", "aba mvp"])], pd.read_csv(os.path.join(DER, "mvp_2026.csv"))])
    aw["lg"] = np.where(aw.award == "aba mvp", "ABA", "NBA")
    aw["winner"] = aw.winner.astype(str).str.lower() == "true"
    aw = aw.merge(lgs, on=["season", "lg"], validate="m:1")
    ft = pd.read_csv(os.path.join(MIRROR, "End of Season Teams.csv"))
    ft = pd.concat([ft[ft.type.isin(["All-NBA", "All-BAA", "All-ABA"]) & (ft.number_tm == "1st")],
                    pd.read_csv(os.path.join(DER, "all_nba_first_2026.csv"))])
    ft = ft.merge(lgs, on=["season", "lg"], validate="m:1")
    assert aw.season.max() == LAST and ft.season.max() == LAST

    adv, po, aw, ft = (d[d.season >= first_season].copy() for d in (adv, po, aw, ft))

    ids = sorted(set(adv.player_id) | set(po.player_id))
    idx = {p: i for i, p in enumerate(ids)}
    names = pd.concat([adv, po]).sort_values("season").drop_duplicates("player_id", keep="last")
    names = names.set_index("player_id").player.reindex(ids).to_numpy()
    P = len(ids)

    adv["p"] = adv.player_id.map(idx)
    adv = adv.sort_values(["p", "season"])
    adv["slot"] = adv.groupby("p").cumcount()
    S = adv.slot.max() + 1

    def grid(col):
        m = np.zeros((P, S))
        m[adv.p.to_numpy(), adv.slot.to_numpy()] = adv[col].to_numpy()
        return m

    po["p"] = po.player_id.map(idx)
    has_mp = po.mp.notna().to_numpy()
    mp = po.mp.fillna(0).to_numpy()
    pre52 = np.zeros(P, bool)
    pre52[po.p[~has_mp].to_numpy()] = True
    fin = po[po.finalist]
    D = dict(
        P=P, ids=np.array(ids), names=names, k_reg=k_reg, k_po=k_po, first_season=first_season,
        reg=[grid("ws0"), grid("va"), grid("vorp0")], reg_L=grid("L"),
        po_p=po.p.to_numpy(), po_L=po.L.to_numpy(), po_lnopp=np.log(16.0 / po.champ_wins.to_numpy()),
        po_val=[po.ws0.to_numpy(), po.va.to_numpy(), po.vorp0.to_numpy()],
        po_mp=mp,
        po_ex=[np.where(has_mp, po.ws.to_numpy() - 0.100 * mp / 48.0, 0.0),   # Win Shares above .100/48
               np.where(has_mp, (po.per.fillna(15.0).to_numpy() - 15.0) * mp, 0.0),  # PER above 15, x minutes
               np.where(has_mp, po.bpm.fillna(0.0).to_numpy() * mp, 0.0)],     # BPM above 0, x minutes
        po_nba=(po.lg != "ABA").to_numpy(),
        rate_min=np.where(pre52, 1000.0, 2000.0),
        win_p=fin.p.to_numpy(), win_share=fin.share.to_numpy(), win_L=fin.L.to_numpy(),
        win_champ=fin.champion.to_numpy(), win_nba=(fin.lg != "ABA").to_numpy(),
        mvp_p=aw.player_id.map(idx).to_numpy(), mvp_share=aw.share.to_numpy(), mvp_L=aw.L.to_numpy(),
        mvp_nba=(aw.lg != "ABA").to_numpy(),
        ft_p=ft.player_id.map(idx).to_numpy(), ft_L=ft.L.to_numpy(), ft_nba=(ft.lg != "ABA").to_numpy(),
    )
    aba = np.zeros((P, S))
    aba[adv.p.to_numpy(), adv.slot.to_numpy()] = (adv.lg == "ABA").to_numpy()
    D["reg_nba"] = aba == 0
    assert not np.isnan(D["mvp_p"]).any() and not np.isnan(D["ft_p"]).any(), "award winner missing from players"
    D["mvp_p"] = D["mvp_p"].astype(int)
    D["ft_p"] = D["ft_p"].astype(int)
    for key in ("po", "win", "mvp", "ft"):  # 0,1,2.. within each player; only the exploratory cap (E1) uses it
        D[key + "_slot"] = pd.Series(D[key + "_p"]).groupby(D[key + "_p"]).cumcount().to_numpy()
    for k, v in D.items():  # a single NaN would silently break divide-by-leader
        for a in (v if isinstance(v, list) else [v]):
            assert not (isinstance(a, np.ndarray) and a.dtype.kind == "f" and np.isnan(a).any()), f"NaN in {k}"
    D["frames"] = dict(adv=adv, po=po, aw=aw, ft=ft, teams=teams, lgs=lgs)
    return D


def lead(x):
    """Divide by the leader, so the best player on this piece has 1.0."""
    m = x.max()
    return x / m if m > 0 else x


def criteria(D, N, jw, g, nu, al, f, eta, aba, cap=None):
    """Five criterion scores (P x 5) for one run. jw = judge weights (WS, PER value, [VORP]).

    cap (exploratory run E1 only): every running total counts just the player's `cap` best seasons.
    """
    P = D["P"]
    J = range(len(jw))

    def blend(parts):
        return lead(sum(jw[j] * lead(parts[j]) for j in J))

    def total(p, w):
        return np.bincount(p, weights=w, minlength=P)

    def topk(m):
        k = min(cap, m.shape[1])
        return np.partition(m, -k, axis=1)[:, -k:].sum(1)

    def best(key, w):  # a running total; with a cap, only the player's largest `cap` seasons
        if cap is None:
            return total(D[key + "_p"], w)
        assert (w >= 0).all(), "the cap needs non-negative season values"
        m = np.zeros((P, D[key + "_slot"].max() + 1))
        m[D[key + "_p"], D[key + "_slot"]] = w
        return topk(m)

    E = np.exp(g * D["reg_L"])
    if not aba:
        E = E * D["reg_nba"]
    adj = [D["reg"][j] * E for j in J]
    peak = blend([np.partition(a, -N, axis=1)[:, -N:].sum(1) / N for a in adj])
    career = blend([a.sum(1) if cap is None else topk(a) for a in adj])

    e = np.exp(g * D["po_L"])
    if not aba:
        e = e * D["po_nba"]
    counted = (e > 0)
    vol = blend([best("po", D["po_val"][j] * e * np.exp(nu * D["po_lnopp"])) for j in J])
    mins = total(D["po_p"], D["po_mp"] * counted)
    ok = mins >= D["rate_min"]
    safe = np.where(mins > 0, mins, 1.0)
    scale = [48.0, 1.0, 1.0]
    rate = blend([np.where(ok, np.clip(total(D["po_p"], D["po_ex"][j] * e) * scale[j] / safe, 0, None), 0.0)
                  for j in J])
    playoffs = lead(al * vol + (1 - al) * rate)

    we = np.exp(g * D["win_L"]) * np.where(D["win_champ"], 1.0, f)
    if not aba:
        we = we * D["win_nba"]
    winning = lead(np.clip(best("win", D["win_share"] * we), 0, None))

    me = np.exp(g * D["mvp_L"]) * (1.0 if aba else D["mvp_nba"])
    fe = np.exp(g * D["ft_L"]) * (1.0 if aba else D["ft_nba"])
    honors = lead(eta * lead(best("mvp", D["mvp_share"] * me)) + (1 - eta) * lead(best("ft", fe)))

    return np.column_stack([peak, career, playoffs, winning, honors])


def rank_scores(sc):
    """R2: leader 1.00, second 0.99, ... zero from 101st, within each criterion."""
    r = (-sc).argsort(axis=0, kind="stable").argsort(axis=0, kind="stable")
    return np.clip(1.0 - r / 100.0, 0, None) * (sc > 0)


def simulate(D, n=10000, seed=23, w_lo=0.05, w_hi=0.50, g_max=1.0, f_lo=0.0, f_hi=0.5,
             scoring="leader", judges=2, check=True, cap=None):
    rng = np.random.default_rng(seed)
    P = D["P"]
    ranks = np.empty((n, P), dtype=np.int16)
    draws = np.empty((n, len(PARAMS)))
    for i in range(n):
        while True:  # flat on the simplex, redraw outside the limits
            w = rng.dirichlet(np.ones(5))
            if w.min() >= w_lo and w.max() <= w_hi:
                break
        N = int(rng.choice([3, 5, 7]))
        om, g, nu, al = rng.random(), rng.random() * g_max, rng.random(), rng.random()
        f, eta, aba = f_lo + rng.random() * (f_hi - f_lo), rng.random(), bool(rng.random() < 0.5)
        jw = (om, 1 - om) if judges == 2 else tuple(rng.dirichlet(np.ones(3)))
        sc = criteria(D, N, jw, g, nu, al, f, eta, aba, cap)
        assert np.isfinite(sc).all() and np.allclose(sc.max(0), 1.0) and sc.min() >= 0, "criterion not on a 0-1 scale"
        if scoring == "rank":
            sc = rank_scores(sc)
        tot = sc @ w
        order = np.argsort(-tot, kind="stable")
        ranks[i, order] = np.arange(1, P + 1)
        draws[i] = [*w, N, jw[0], g, nu, al, f, eta, aba]
        if check and i < 25:  # sanity check 3: ahead on every piece => ahead overall
            top = order[:40]
            a, b = np.meshgrid(top, top, indexing="ij")
            dom = (sc[a] >= sc[b]).all(-1) & (sc[a] > sc[b]).any(-1)
            assert (tot[a][dom] > tot[b][dom]).all(), "a dominated player outranked his dominator"
    return draws, ranks


def summary(D, ranks, top=60):
    df = pd.DataFrame({
        "player": D["names"], "player_id": D["ids"],
        "first_pct": (ranks == 1).mean(0) * 100, "top3_pct": (ranks <= 3).mean(0) * 100,
        "top5_pct": (ranks <= 5).mean(0) * 100, "top10_pct": (ranks <= 10).mean(0) * 100,
        "avg_rank": ranks.mean(0), "best_rank": ranks.min(0), "worst_rank": ranks.max(0),
    })
    return df.sort_values("avg_rank").head(top).reset_index(drop=True)


def col(D, pid):
    return int(np.where(D["ids"] == pid)[0][0])


def simple_models(D):
    """One-stat rankings for the story. Reported exactly as they come out."""
    f = D["frames"]
    out = {}
    po, adv = f["po"], f["adv"]
    nm = dict(zip(D["ids"], D["names"]))

    def top(s, n=12, digits=1):
        s = s.sort_values(ascending=False).head(n)
        return [[nm.get(i, i), round(float(v), digits)] for i, v in s.items()]

    rings = po[po.champion & (po.lg != "ABA")].groupby("player_id").size()
    out["v0.1 titles (NBA/BAA, played in that title run)"] = top(rings, 15, 0)
    tot = pd.read_csv(os.path.join(MIRROR, "Player Totals.csv"))
    tot = tot[(tot.season <= LAST) & (tot.lg != "ABA")].assign(t=lambda d: d.team.str.contains("TM"))
    tot = tot.sort_values("t", ascending=False).drop_duplicates(["season", "lg", "player_id"])
    c = tot.groupby("player_id")[["pts", "g"]].sum()
    out["v0.2 career points (NBA/BAA regular season)"] = top(c.pts, 12, 0)
    out["v0.3 points per game (min 400 games)"] = top((c.pts / c.g)[c.g >= 400], 12, 2)
    aw = f["aw"]
    out["v0.4 MVP awards (NBA)"] = top(aw[(aw.winner) & (aw.lg == "NBA")].groupby("player_id").size(), 12, 0)
    raw = pd.read_csv(os.path.join(MIRROR, "Advanced.csv"))
    raw = raw[raw.season <= LAST].assign(t=lambda d: d.team.str.contains("TM"))
    raw = raw.sort_values("t", ascending=False).drop_duplicates(["season", "lg", "player_id"])
    nba = raw[raw.lg != "ABA"]
    out["v0.5 career Win Shares (NBA/BAA)"] = top(nba.groupby("player_id").ws.sum(), 12, 1)
    out["v0.5b career Win Shares (NBA/BAA + ABA)"] = top(raw.groupby("player_id").ws.sum(), 12, 1)
    m = nba[nba.mp.notna()].assign(perm=lambda d: d.per.fillna(0) * d.mp)
    cm = m.groupby("player_id")[["ws", "mp", "perm", "g"]].sum()
    ws48, per = cm.ws / cm.mp * 48, cm.perm / cm.mp
    out["v0.6 WS per 48, no minimum (name, WS/48)"] = top(ws48[cm.mp > 0], 8, 3)
    out["v0.6 WS per 48, no minimum (career minutes of those leaders)"] = \
        [[nm.get(i, i), int(cm.mp[i]), int(cm.g[i])] for i in ws48[cm.mp > 0].sort_values(ascending=False).head(8).index]
    out["v0.6 PER, no minimum (name, minutes-weighted PER)"] = top(per[cm.mp > 0], 8, 1)
    out["v0.6 PER, no minimum (career minutes, games)"] = \
        [[nm.get(i, i), int(cm.mp[i]), int(cm.g[i])] for i in per[cm.mp > 0].sort_values(ascending=False).head(8).index]
    out["v0.6 WS per 48, min 15,000 minutes"] = top(ws48[cm.mp >= 15000], 12, 4)
    out["v0.6 PER (minutes-weighted), min 15,000 minutes"] = top(per[cm.mp >= 15000], 12, 2)
    out["v0.7 career VORP (exists from 1973-74)"] = top(nba.groupby("player_id").vorp.sum(), 12, 1)
    out["v0.7 VORP for pre-1974 legends"] = [[nm[i], None if nba[nba.player_id == i].vorp.isna().all()
                                              else round(float(nba[nba.player_id == i].vorp.sum()), 1)]
                                             for i in ("russebi01", "chambwi01", "mikange01", "roberos01", "westje01")]
    for label, aba in (("ABA counted", True), ("ABA not counted", False)):
        sc = criteria(D, 5, (0.5, 0.5), 0.5, 0.5, 0.5, 0.25, 0.5, aba)
        t = pd.Series(sc @ np.full(5, 0.2), index=D["ids"]).sort_values(ascending=False).head(15)
        out[f"v0.8 five criteria, equal weights, middle settings ({label})"] = \
            [[nm[i], round(float(v), 3), *[round(float(x), 2) for x in sc[col(D, i)]]] for i, v in t.items()]
    return out


def beliefs(D, draws, ranks, min_pct=0.5):
    rows = [dict(player="ALL RUNS", runs=len(draws), **dict(zip(PARAMS, draws.mean(0))))]
    first = (ranks == 1)
    for p in np.argsort(-first.sum(0)):
        if first[:, p].mean() * 100 < min_pct:
            break
        rows.append(dict(player=D["names"][p], runs=int(first[:, p].sum()),
                         **dict(zip(PARAMS, draws[first[:, p]].mean(0)))))
    return pd.DataFrame(rows)


def splits(D, draws, ranks, players):
    d = pd.DataFrame(draws, columns=PARAMS)
    cuts = {
        "era dial low (0-.33)": d.era_dial < 1 / 3, "era dial mid": d.era_dial.between(1 / 3, 2 / 3),
        "era dial high (.67-1)": d.era_dial > 2 / 3,
        "judge: mostly PER value (<.33 WS)": d.judge_ws < 1 / 3, "judge: mostly Win Shares (>.67 WS)": d.judge_ws > 2 / 3,
        "ABA counts": d.aba_counts == 1, "ABA does not count": d.aba_counts == 0,
        "playoff length dial low": d.playoff_length_dial < 1 / 3, "playoff length dial high": d.playoff_length_dial > 2 / 3,
        "playoffs: mostly rate (<.33 volume)": d.playoff_volume < 1 / 3, "playoffs: mostly volume (>.67)": d.playoff_volume > 2 / 3,
        "peak = best 3": d.peak_seasons == 3, "peak = best 7": d.peak_seasons == 7,
        "finals losses worth little (<.17)": d.finals_loss_credit < 1 / 6, "finals losses worth more (>.33)": d.finals_loss_credit > 1 / 3,
    }
    for c in CRITERIA:
        cuts[f"{c} weight is the largest"] = d[[f"w_{x}" for x in CRITERIA]].idxmax(axis=1) == f"w_{c}"
    rows = []
    for name, m in cuts.items():
        m = m.to_numpy()
        rows.append(dict(split=name, runs=int(m.sum()),
                         **{D["names"][p]: round((ranks[m, p] == 1).mean() * 100, 1) for p in players}))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    os.makedirs(RES, exist_ok=True)
    D = load()
    f = D["frames"]
    checks = []

    # sanity check 5: known values reproduce
    po, raw = f["po"], pd.read_csv(os.path.join(MIRROR, "Advanced.csv"))
    titles = po[po.champion & (po.lg != "ABA")].groupby("player_id").size()
    mj_ws = round(raw[(raw.player_id == "jordami01") & (raw.season <= LAST)].ws.sum(), 1)
    known = dict(jordan_titles=int(titles["jordami01"]), russell_titles=int(titles["russebi01"]),
                 horry_titles=int(titles["horryro01"]), jordan_career_ws=mj_ws)
    # season values in the mirror are rounded to 0.1, so the career sum can be off by a rounding step
    assert (known["jordan_titles"], known["russell_titles"], known["horry_titles"]) == (6, 11, 7), known
    assert abs(known["jordan_career_ws"] - 214.0) <= 0.2, known
    checks.append(f"5 known values: PASS {known}")
    print("players", D["P"], "| k_reg", round(D["k_reg"], 3), "| k_po", round(D["k_po"], 3))

    json.dump(simple_models(D), open(os.path.join(RES, "simple_models.json"), "w"), indent=1, ensure_ascii=False)

    draws, ranks = simulate(D, seed=23)
    checks.append("3 dominance (first 25 runs, top 40): PASS")
    main = summary(D, ranks)
    main.round(2).to_csv(os.path.join(RES, "main_summary.csv"), index=False)
    top = [col(D, i) for i in main.player_id.head(12)]
    pw = pd.DataFrame([[round((ranks[:, a] < ranks[:, b]).mean() * 100, 1) if a != b else np.nan for b in top]
                       for a in top], index=D["names"][top], columns=D["names"][top])
    pw.to_csv(os.path.join(RES, "pairwise_row_beats_column_pct.csv"))
    beliefs(D, draws, ranks).round(3).to_csv(os.path.join(RES, "beliefs.csv"), index=False)
    winners = [p for p in np.argsort(-(ranks == 1).sum(0)) if (ranks[:, p] == 1).any()]
    splits(D, draws, ranks, winners[:8]).to_csv(os.path.join(RES, "splits_first_place_pct.csv"), index=False)
    np.savez_compressed(os.path.join(RES, "draws_seed23.npz"), draws=draws, params=np.array(PARAMS),
                        top25=np.argsort(ranks, axis=1)[:, :25].astype(np.int16), ids=D["ids"], names=D["names"])

    horry = ranks[:, col(D, "horryro01")]
    checks.append(f"2 Robert Horry never top 50: {'PASS' if horry.min() > 50 else 'FAIL'} "
                  f"(best rank {horry.min()}, average {horry.mean():.0f})")

    rob = {"main (seed 23)": summary(D, ranks, 15)}
    d2, r2 = simulate(D, seed=6, check=False)
    rob["seed 6"] = summary(D, r2, 15)
    diff = np.abs((ranks == 1).mean(0) - (r2 == 1).mean(0)).max() * 100
    checks.append(f"4 second seed: {'PASS' if diff <= 1.5 else 'FAIL'} (largest first-place gap {diff:.2f} points)")
    for name, kw in [("R1 weights 0-100%", dict(w_lo=0.0, w_hi=1.0)),
                     ("R2 rank scoring", dict(scoring="rank")),
                     ("R4 harsher era dial (0-2)", dict(g_max=2.0)),
                     ("R5 finals losses count against", dict(f_lo=-0.5, f_hi=0.0))]:
        rob[name] = summary(D, simulate(D, seed=23, check=False, **kw)[1], 15)
    D3 = load(first_season=1974)
    rob["R3 modern only (1973-74 on) + VORP judge"] = summary(D3, simulate(D3, seed=23, judges=3, check=False)[1], 15)
    pd.concat([d.assign(run=k) for k, d in rob.items()]).round(2).to_csv(os.path.join(RES, "robustness.csv"), index=False)

    open(os.path.join(RES, "checks.txt"), "w").write("\n".join(checks) + "\n")
    print("\n".join(checks))
    print(main.head(25).round(2).to_string())
