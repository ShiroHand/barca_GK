"""Turn cached raw files into one table: every opponent shot at Barça's goal, one row each."""
import collections
import html as htmlmod
import json
import math
import re
import unicodedata
from functools import lru_cache

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

from . import config as C

EHF_LOC = {"CLD": "9m_C", "LLD": "9m_L", "RLD": "9m_R", "CSD": "6m_C", "LSD": "6m_L", "RSD": "6m_R",
           "LW": "wing_L", "RW": "wing_R", "PTY": "7m"}
ASB_ZONE = {"IZQUIERDA 6M": "6m_L", "CENTRO 6M": "6m_C", "DERECHA 6M": "6m_R", "IZQUIERDA 9M": "9m_L",
            "CENTRO 9M": "9m_C", "DERECHA 9M": "9m_R", "EXTREMO IZQUIERDO": "wing_L", "EXTREMO DERECHO": "wing_R",
            "7 METROS": "7m", "CAMPO CONTRARIO": "own_half"}
ASB_POS = {"PO": "GK", "EI": "LW", "ED": "RW", "LI": "LB", "LD": "RB", "CE": "CB", "PI": "PV"}
EHF_POS = {"Left Back": "LB", "Right Back": "RB", "Centre Back": "CB", "Left Wing": "LW", "Right Wing": "RW",
           "Line Player": "PV", "Goalkeeper": "GK"}
MESES = {m: i + 1 for i, m in enumerate(["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                                         "septiembre", "octubre", "noviembre", "diciembre"])}


def _norm(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def gk_name(s):
    if not isinstance(s, str):
        return s
    s = htmlmod.unescape(htmlmod.unescape(s))
    n = _norm(s)
    for k, v in C.GK_NAMES.items():
        if k in n:
            return v
    return s


def _unesc(s):
    return htmlmod.unescape(htmlmod.unescape(s)) if isinstance(s, str) else s


# ====================================================================== EHF
def _ath(c):
    return (c.get("composition") or {}).get("athlete") or []


def parse_ehf():
    shots, susp, matches = [], [], []
    for f in sorted(p for p in (C.RAW / "ehf").glob("*.json") if not p.name.startswith("_")):
        mid = f.stem
        d = json.loads(f.read_text())
        ev = d["events"][0] if isinstance(d["events"], list) else d["events"]
        L = d["lineup"]
        home, away = L["homeTeam"]["team"]["name"], L["guestTeam"]["team"]["name"]
        bar_home = "Bar" in home
        pos = {p["id"]: p.get("playingPosition") for s in ("homeTeam", "guestTeam") for p in L[s]["players"]}
        det = json.dumps(d.get("_details") or {})
        m = re.search(r'"cet": ?"([0-9T:-]+)"', det) or re.search(r'"local": ?"([0-9T:-]+)', det)
        date = pd.Timestamp(m.group(1)).strftime("%Y-%m-%d") if m else None
        rnd = "GP" if mid[10:12] == "01" else ("MR" if mid[10:12] == "03" else "KO")
        opp = away if bar_home else home
        acts = ev["actions"]["action"]
        last = acts[-1]
        bs, os_ = (last["scoreH"], last["scoreA"]) if bar_home else (last["scoreA"], last["scoreH"])
        matches.append(dict(comp="CL", match_id=mid, round=rnd, date=date, opponent=opp, bar_home=bar_home,
                            final_bar=bs, final_opp=os_))
        # official goalkeeper figures, for validation
        ps = d["playerstats"]
        side = "homeTeam" if "Bar" in ps["homeTeam"]["team"]["name"] else "guestTeam"
        for p in ps[side]["players"]:
            rec = int(p["score"].get("goalkeeperRecievedShots") or 0)
            if rec:
                matches[-1].setdefault("official", {})[gk_name(p["person"]["lastName"])] = (
                    int(p["score"]["goalkeeperSaves"]), rec)
        for a in acts:
            mm, ss = map(int, a["when"].split(":"))
            t = mm * 60 + ss
            comps = a.get("competitor", [])
            team0 = comps[0]["description"].get("teamname") if comps else ""
            is_bar = "Bar" in (team0 or "")
            if a["action"] in ("TMS", "RC"):
                pl = [x for c in comps[:1] for x in _ath(c)]
                susp.append(dict(match_id=mid, abs_s=t, team="bar" if is_bar else "opp", kind=a["action"],
                                 player=pl[0]["description"]["familyName"] if pl else None))
            if a["action"] != "SHOT" or is_bar:
                continue
            sh = [x for x in _ath(comps[0]) if x.get("role") == "SCR"]
            gk = [x for c in comps for x in _ath(c) if x.get("role") == "GK" and c["description"].get("teamname") != team0]
            gkn = gk_name(gk[0]["description"]["familyName"]) if gk else None
            res = {"GOAL": "GOAL" if gkn else "GOAL_EMPTY", "SAVE": "SAVE", "POST": "MISS", "MISS": "MISS",
                   "BLC": "BLOCK"}[a["result"]]
            sH, sA = a["scoreH"], a["scoreA"]
            shots.append(dict(comp="CL", match_id=mid, period=a["period"], abs_s=t, k=a["order"],
                              bar_score=sH if bar_home else sA, opp_score=sA if bar_home else sH,
                              shooter=sh[0]["description"]["familyName"] if sh else None,
                              shooter_pos=EHF_POS.get(pos.get(sh[0]["code"])) if sh else None,
                              zone=EHF_LOC.get(a.get("loc")), result=res, gk=gkn, gk_src="recorded"))
    return pd.DataFrame(shots), pd.DataFrame(susp), matches


# =================================================================== ASOBAL
def _rows(pid):
    soup = BeautifulSoup((C.RAW / "asobal" / f"{pid}_acc.html").read_bytes().decode("latin-1"), "html.parser")
    out = []
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) != 3:
            continue
        cell = lambda td: (td.get_text(" ", strip=True).replace("\xa0", " "), [i.get("title") for i in td.find_all("i")])
        sc, tm = tds[1].find("h4"), tds[1].find("h5")
        if tm is None or sc is None:
            continue
        out.append((cell(tds[0]), sc.get_text(strip=True), tm.get_text(strip=True), cell(tds[2])))
    return out


def _actor(t):
    m = re.match(r"^(\d+)\s*-\s*(.+?)\s*\(([A-Z]*)\)\s*(.*)$", t)
    return (m.group(2).strip(), m.group(3), m.group(4).strip()) if m else (None, None, t.strip())


def _zone(desc):
    for k, v in ASB_ZONE.items():
        if desc.endswith(k):
            return v
    return None


def _box(pid):
    lines = BeautifulSoup((C.RAW / "asobal" / f"{pid}_res.html").read_bytes().decode("latin-1"),
                          "html.parser").get_text("\n", strip=True).split("\n")
    blocks, cur = [], None
    for i, ln in enumerate(lines):
        if ln == "Paradas" and lines[i - 1] == "Nombre":
            cur = []
            blocks.append(cur)
        elif cur is not None and ln == "TOTAL":
            cur = None
        elif cur is not None and "(PO)" in ln:
            m = re.match(r"(\d+)/(\d+)", lines[i + 1])
            cur.append((gk_name(re.sub(r"\s*\(PO\)", "", ln)), int(m.group(1)), int(m.group(2))))
    return blocks


def attribute(seq, box, sw=1.0, none_own=0.0, none_other=3.0):
    """Assign each goal conceded (unknown GK) to a goalkeeper.

    seq: list of ('S', gk) for saves (GK known) or ('G', own_half) for goals.
    box: {gk: goals conceded in the official box score}.
    Among all labelings that match the box score, keep those with the fewest goalkeeper changes
    (a goal may also be labelled NONE = not counted against any GK, at a cost). Returns, for every
    event, the share of those optimal labelings giving each label.
    """
    gks = list(box)
    target = tuple(box[g] for g in gks)
    n = len(seq)

    def trans(i, cur, cnt):
        ev = seq[i]
        if ev[0] == "S":
            return [(ev[1], ev[1], cnt, 0 if cur in (None, ev[1]) else sw)]
        out = []
        for idx, g in enumerate(gks):
            nc = list(cnt)
            nc[idx] += 1
            if nc[idx] <= target[idx]:
                out.append((g, g, tuple(nc), 0 if cur in (None, g) else sw))
        out.append(("NONE", cur, cnt, none_own if ev[1] else none_other))
        return out

    @lru_cache(None)
    def back(i, cur, cnt):
        if i == n:
            return (0.0, 1) if cnt == target else (math.inf, 0)
        best = (math.inf, 0)
        for _, ncur, nc, add in trans(i, cur, cnt):
            r = back(i + 1, ncur, nc)
            tot = r[0] + add
            if tot < best[0] - 1e-9:
                best = (tot, r[1])
            elif abs(tot - best[0]) < 1e-9:
                best = (best[0], best[1] + r[1])
        return best

    start = (None, tuple([0] * len(gks)))
    total = back(0, *start)
    if math.isinf(total[0]):
        return None
    layer, probs = {start: (0.0, 1)}, []
    for i in range(n):
        nl, w_lab = {}, collections.Counter()
        for (cur, cnt), (c, w) in layer.items():
            for lab, ncur, nc, add in trans(i, cur, cnt):
                r = back(i + 1, ncur, nc)
                if abs(c + add + r[0] - total[0]) < 1e-9:
                    w_lab[lab] += w * r[1]
                    k = (ncur, nc)
                    nl[k] = (c + add, nl.get(k, (0, 0))[1] + w)
        layer = nl
        s = sum(w_lab.values())
        probs.append({k: v / s for k, v in w_lab.items()})
    back.cache_clear()
    return total, probs


def parse_asobal():
    shots, susp, matches = [], [], []
    for f in sorted((C.RAW / "asobal").glob("*_acc.html")):
        pid = f.name.split("_")[0]
        page = (C.RAW / "asobal" / f"{pid}_page.html").read_bytes().decode("latin-1")
        v = {k: _unesc(re.search(rf'var {k} = "([^"]*)"', page).group(1)) for k in ["sloc", "svis", "eloc", "evis", "jor"]}
        bar_home = v["sloc"] == C.ASOBAL_TEAM
        dm = re.search(r"(\d{1,2}) de (\w+) de (\d{4})", page)
        date = f"{dm.group(3)}-{MESES[dm.group(2).lower()]:02d}-{int(dm.group(1)):02d}"
        box_all = _box(pid)
        box = box_all[0 if bar_home else 1]
        ms = []
        period, last, k = "H1", -1, 0
        for (lt, li), sc, tm, (rt, ri) in _rows(pid):
            mm, ss = map(int, tm.split(":"))
            t = mm * 60 + ss
            if period == "H1" and t + 120 < last:
                period = "H2"
            last = t
            abs_s = t + (1800 if period == "H2" else 0)
            k += 1
            sH, sA = map(int, sc.split("-"))
            bar, opp = ((lt, li), (rt, ri)) if bar_home else ((rt, ri), (lt, li))
            base = dict(comp="ASOBAL", match_id=pid, period=period, abs_s=abs_s, k=k,
                        bar_score=sH if bar_home else sA, opp_score=sA if bar_home else sH)
            for side, (txt, ic) in (("bar", bar), ("opp", opp)):
                icn = _norm(ic[0]) if ic else ""
                if "exclus" in icn or "descalif" in icn:
                    susp.append(dict(match_id=pid, abs_s=abs_s, team=side, kind="RC" if "descalif" in icn else "TMS",
                                     player=_actor(txt)[0] or txt))
            name, pos, desc = _actor(opp[0])
            bname, bpos, bdesc = _actor(bar[0])
            row = dict(base, shooter=_unesc(name), shooter_pos=ASB_POS.get(pos))
            if desc.startswith("GOL"):
                ms.append(dict(row, zone=_zone(desc) if desc != "GOL" else None, result="GOAL", gk=None, gk_src="inferred"))
            elif bpos == "PO" and bdesc.startswith("PARADA"):
                ms.append(dict(row, zone=_zone(bdesc), result="SAVE", gk=gk_name(bname), gk_src="recorded"))
            elif desc == "POSTE/FUERA":
                ms.append(dict(row, zone=None, result="MISS", gk=None, gk_src=None))
            elif desc == "LANZAMIENTO BLOQUEADO":
                ms.append(dict(row, zone=None, result="BLOCK", gk=None, gk_src=None))
        # --- goalkeeper attribution of goals conceded
        goals_box = {g: fc - sv for g, sv, fc in box if fc > 0}
        idx = [i for i, r in enumerate(ms) if r["result"] in ("SAVE", "GOAL")]
        seq = [("S", ms[i]["gk"]) if ms[i]["result"] == "SAVE" else ("G", ms[i]["zone"] == "own_half") for i in idx]
        res = attribute(seq, goals_box)
        note = ""
        if res is None:
            note = "no assignment matches the box score"
        else:
            (cost, ways), probs = res
            for i, p in zip(idx, probs):
                if ms[i]["result"] == "GOAL":
                    lab = max(p, key=p.get)
                    ms[i]["gk"] = None if lab == "NONE" else lab
                    ms[i]["gk_prob"] = round(p[lab], 3)
                    if lab == "NONE":
                        ms[i]["result"] = "GOAL_EMPTY"
            note = f"{ways} optimal assignment(s)"
        shots += ms
        matches.append(dict(comp="ASOBAL", match_id=pid, round=f"J{v['jor']}", date=date,
                            opponent=v["evis"] if bar_home else v["eloc"], bar_home=bar_home,
                            final_bar=ms[-1]["bar_score"] if ms else None, final_opp=ms[-1]["opp_score"] if ms else None,
                            official={g: (sv, fc) for g, sv, fc in box if fc > 0}, attribution=note))
    return pd.DataFrame(shots), pd.DataFrame(susp), matches


# ================================================================== combine
def build():
    se, sue, me = parse_ehf()
    sa, sua, ma = parse_asobal()
    S = pd.concat([se, sa], ignore_index=True)
    SU = pd.concat([sue, sua], ignore_index=True)
    M = pd.DataFrame(me + ma)
    from .fetch import live_ids
    M["live"] = M.match_id.astype(str).isin(live_ids())
    S = S.merge(M[["match_id", "round", "date", "opponent", "bar_home", "live"]], on="match_id", how="left")
    S["final_score"] = S.match_id.map({r.match_id: f"{r.final_bar}-{r.final_opp}" for r in M.itertuples()})
    if "gk_prob" not in S:
        S["gk_prob"] = np.nan
    S.loc[S.gk_src == "recorded", "gk_prob"] = 1.0
    S = S.sort_values(["date", "match_id", "abs_s", "k"]).reset_index(drop=True)
    # score before the shot
    S["opp_before"] = S.opp_score - S.result.isin(["GOAL", "GOAL_EMPTY"]).astype(int)
    S["diff_before"] = S.bar_score - S.opp_before
    # numerical situation: a 2-minute suspension (or red card not tied to a 3rd suspension) is active for 120 s
    if len(SU):
        SU["key"] = SU.match_id + "_" + SU.abs_s.astype(str) + "_" + SU.player.astype(str)
        dup = SU.groupby("key").kind.transform(lambda k: (k == "RC").any() and (k != "RC").any())
        SU = SU[~(dup & (SU.kind == "RC"))]

    def active(mid, t, team):
        x = SU[(SU.match_id == mid) & (SU.team == team)] if len(SU) else SU
        return int(((x.abs_s <= t) & (t < x.abs_s + 120)).sum()) if len(x) else 0

    S["bar_susp"] = [active(m, t, "bar") for m, t in zip(S.match_id, S.abs_s)]
    S["opp_susp"] = [active(m, t, "opp") for m, t in zip(S.match_id, S.abs_s)]
    S["numbers"] = np.select([S.bar_susp > S.opp_susp, S.bar_susp < S.opp_susp], ["shorthanded", "powerplay"], "even")
    S["venue"] = np.where(S.bar_home, "home", "away")
    S["minute"] = (S.abs_s / 60).round(3)
    S["zone_group"] = S.zone.map(lambda z: z.split("_")[0] if isinstance(z, str) else "unknown")
    S["on_target"] = S.result.isin(["GOAL", "SAVE"]) & S.gk.notna()
    S["saved"] = (S.result == "SAVE").astype(int)
    # goalkeeper stint features (on-target shots with a known GK)
    for c in ["stint", "stint_start_min", "shot_in_stint", "prev_saved", "gap_prev_s", "cum_sv_before"]:
        S[c] = np.nan
    for mid, g in S[S.on_target].groupby("match_id"):
        stint, prevgk, start, n, prev, prevt = 0, None, None, 0, np.nan, None
        for i, r in g.iterrows():
            if r.gk != prevgk:
                stint, prevgk, start, n, prev = stint + 1, r.gk, r.minute, 0, np.nan
            n += 1
            S.loc[i, ["stint", "stint_start_min", "shot_in_stint", "prev_saved", "gap_prev_s"]] = [
                stint, start, n, prev, (r.abs_s - prevt) if prevt is not None else np.nan]
            prev, prevt = r.saved, r.abs_s
    S["min_in_stint"] = S.minute - S.stint_start_min
    # bands used in the dashboard
    S["time_band"] = pd.cut(S.minute, [0, 10, 20, 30, 40, 50, 61], right=False,
                            labels=["0-10", "10-20", "20-30", "30-40", "40-50", "50-60"]).astype(str)
    S["diff_band"] = pd.cut(S.diff_before, [-99, -1, 2, 5, 99], labels=["trailing", "0_to_2", "3_to_5", "6_plus"]).astype(str)
    S["stint_band"] = pd.cut(S.min_in_stint, [-0.01, 10, 20, 30, 61], labels=["0-10", "10-20", "20-30", "30+"]).astype(str)
    S["shot_in_stint_band"] = pd.cut(S.shot_in_stint, [0, 5, 10, 20, 999], labels=["1-5", "6-10", "11-20", "21+"]).astype(str)
    S["prev_band"] = S.prev_saved.map({1: "prev_save", 0: "prev_goal"})
    S["gap_band"] = pd.cut(S.gap_prev_s, [-1, 60, 180, 99999], labels=["under_1min", "1_to_3min", "over_3min"]).astype(str)
    for c in ["stint_band", "shot_in_stint_band", "gap_band", "time_band", "diff_band"]:
        S.loc[S[c] == "nan", c] = None
    return S, M
