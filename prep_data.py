"""Turn the saved Basketball-Reference pages into tidy CSVs (data/derived/).

Run:  python3 -I prep_data.py
"""
import glob
import json
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw_bref")
OUT = os.path.join(HERE, "data", "derived")
os.makedirs(OUT, exist_ok=True)

PLAYER = re.compile(r"\[(.+?)\]\(https://www\.basketball-reference\.com/players/\w/(\w+)\.html\)")
TEAM = re.compile(r"/teams/(\w+)/\d{4}\.html")


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def num(x):
    x = x.replace(",", "").strip()
    try:
        return float(x)
    except ValueError:
        return None


def playoff_tables():
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "playoffs_*_advanced.json"))):
        lg, season = re.search(r"playoffs_(\w+)_(\d{4})_advanced", f).groups()
        md = json.load(open(f))["markdown"]
        head = None
        n = 0
        for line in md.splitlines():
            if not line.startswith("|"):
                continue
            c = cells(line)
            if c[0] == "Rk":
                head = {name: i for i, name in enumerate(c) if name}
                continue
            m = PLAYER.search(c[1]) if len(c) > 1 else None
            if head is None or not m or not c[0].isdigit():
                continue
            t = TEAM.search(c[head["Tm"]] if "Tm" in head else c[head["Team"]])
            rows.append({
                "season": int(season), "lg": lg, "player": m.group(1), "player_id": m.group(2),
                "team": t.group(1) if t else None,
                "g": num(c[head["G"]]), "mp": num(c[head["MP"]]), "per": num(c[head["PER"]]),
                "ws": num(c[head["WS"]]), "ws_48": num(c[head["WS/48"]]),
                "bpm": num(c[head["BPM"]]), "vorp": num(c[head["VORP"]]),
            })
            n += 1
        assert n >= 40, f"{f}: only {n} player rows parsed"
    df = pd.DataFrame(rows)
    assert df.team.notna().all() and df.ws.notna().all(), "playoff row missing team or WS"
    assert not df.duplicated(["season", "lg", "player_id"]).any(), "duplicate playoff rows"
    return df


def series_table():
    md = json.load(open(os.path.join(RAW, "playoffs_series.json")))["markdown"]
    rows = []
    for line in md.splitlines():
        if not line.startswith("| ["):
            continue
        c = cells(line)
        yr = re.match(r"\[(\d{4})\]", c[0])
        lg = re.match(r"\[(\w+)\]", c[1])
        teams = [(i, TEAM.search(x).group(1)) for i, x in enumerate(c) if TEAM.search(x)][:2]
        if not yr or not lg or len(teams) < 2:
            continue
        name = re.match(r"\[(.+?)\]", c[2])
        rows.append({
            "season": int(yr.group(1)), "lg": lg.group(1), "series": name.group(1) if name else c[2],
            "winner": teams[0][1], "w_wins": int(c[teams[0][0] + 1]),
            "loser": teams[1][1], "l_wins": int(c[teams[1][0] + 1]),
        })
    df = pd.DataFrame(rows)
    assert (df.w_wins >= df.l_wins).all(), "winner column has fewer wins than loser column"
    return df


def team_results(se, po):
    """Playoff wins and losses per team, as counted in the player stats.

    Tiebreaker games are not part of Basketball-Reference's playoff stats, so they are dropped.
    The 1954 round robin is not on the series page; records below are from playoffs/NBA_1954.html.
    """
    s = se[~se.series.str.contains("Tiebreak")]
    w = pd.concat([s.rename(columns={"winner": "team", "w_wins": "wins", "l_wins": "losses"}),
                   s.rename(columns={"loser": "team", "l_wins": "wins", "w_wins": "losses"})])
    rr = pd.DataFrame([(1954, "NBA", t, a, b) for t, a, b in
                       [("SYR", 4, 0), ("BOS", 2, 2), ("NYK", 0, 4), ("MNL", 3, 0), ("ROC", 2, 1), ("FTW", 0, 4)]],
                      columns=["season", "lg", "team", "wins", "losses"])
    t = pd.concat([w[["season", "lg", "team", "wins", "losses"]], rr]).groupby(
        ["season", "lg", "team"], as_index=False).sum()
    fin = s[s.series == "Finals"]
    assert len(fin) == 89 and not fin.duplicated(["season", "lg"]).any()
    t = t.merge(fin[["season", "lg", "winner", "loser"]], on=["season", "lg"])
    t["champion"] = t.team == t.winner
    t["finalist"] = t.champion | (t.team == t.loser)
    t = t.drop(columns=["winner", "loser"])
    g = po.groupby(["season", "lg", "team"], as_index=False).g.max()
    chk = t.merge(g, on=["season", "lg", "team"], how="outer")
    bad = chk[chk.wins + chk.losses != chk.g]
    assert bad.empty, f"team games do not match player games:\n{bad}"
    return t


def awards_2026():
    md = json.load(open(os.path.join(RAW, "awards_awards_2026.json")))["markdown"]
    sec = {h: body for h, body in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", md, flags=re.M | re.S)}
    mvp, first = [], []
    for line in next(b for h, b in sec.items() if h.startswith("Most Valuable Player")).splitlines():
        c = cells(line) if line.startswith("|") else []
        m = PLAYER.search(c[1]) if len(c) > 7 else None
        if m:
            mvp.append({"season": 2026, "award": "nba mvp", "player": m.group(1), "player_id": m.group(2),
                        "pts_won": num(c[5]), "pts_max": num(c[6]), "share": num(c[7]),
                        "winner": c[0] == "1"})
    for line in sec["All-NBA Teams"].splitlines():
        c = cells(line) if line.startswith("|") else []
        m = PLAYER.search(c[2]) if len(c) > 3 else None
        if m and c[0].startswith("1"):
            first.append({"season": 2026, "lg": "NBA", "type": "All-NBA", "number_tm": "1st",
                          "player": m.group(1), "player_id": m.group(2)})
    assert len(first) == 5 and sum(r["winner"] for r in mvp) == 1, (len(first), len(mvp))
    return pd.DataFrame(mvp), pd.DataFrame(first)


if __name__ == "__main__":
    po = playoff_tables()
    po.to_csv(os.path.join(OUT, "playoffs_advanced.csv"), index=False)
    se = series_table()
    se.to_csv(os.path.join(OUT, "playoff_series.csv"), index=False)
    team_results(se, po).to_csv(os.path.join(OUT, "playoff_teams.csv"), index=False)
    mvp, first = awards_2026()
    mvp.to_csv(os.path.join(OUT, "mvp_2026.csv"), index=False)
    first.to_csv(os.path.join(OUT, "all_nba_first_2026.csv"), index=False)
    print("playoff rows", len(po), "| postseasons", po.groupby(["lg", "season"]).ngroups,
          "| series", len(se), "| mvp rows", len(mvp), "| first team", list(first.player))
