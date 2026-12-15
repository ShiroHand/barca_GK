"""Summaries, save rates by condition, and the logistic model."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from scipy.optimize import minimize_scalar
from scipy.special import betaln
import statsmodels.formula.api as smf

# Goalkeepers of the season, most shots faced first; run_update sets this from the data.
GKS = ["Hernández", "Hallgrímsson", "Novaković"]
# Practical scale: results are also expressed per match of SHOTS_PER_MATCH shots on target, and the smallest
# worthwhile change (SWC) is one goal per match, i.e. 100 / SHOTS_PER_MATCH percentage points of save rate.
SHOTS_PER_MATCH = 50
SWC_PTS = 100 / SHOTS_PER_MATCH

FACTORS = ["zone", "zone_group", "shot_diff", "shooter_pos", "time_band", "diff_band", "numbers", "stint_band",
           "shot_in_stint_band", "prev_band", "gap_band", "venue", "comp"]
LEVEL_ORDER = {
    "zone": ["6m_L", "6m_C", "6m_R", "9m_L", "9m_C", "9m_R", "wing_L", "wing_R", "7m", "own_half"],
    "zone_group": ["6m", "9m", "wing", "7m", "own", "unknown"],
    "shot_diff": ["hard", "medium", "easy"],
    "shooter_pos": ["LW", "LB", "CB", "RB", "RW", "PV", "GK"],
    "time_band": ["0-10", "10-20", "20-30", "30-40", "40-50", "50-60"],
    "diff_band": ["trailing", "0_to_2", "3_to_5", "6_plus"],
    "numbers": ["even", "shorthanded", "powerplay"],
    "stint_band": ["0-10", "10-20", "20-30", "30+"],
    "shot_in_stint_band": ["1-5", "6-10", "11-20", "21+"],
    "prev_band": ["prev_save", "prev_goal"],
    "gap_band": ["under_1min", "1_to_3min", "over_3min"],
    "venue": ["home", "away"],
    "comp": ["ASOBAL", "CL"],
}


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def _rate(sub):
    n, k = len(sub), int(sub.saved.sum())
    lo, hi = wilson(k, n)
    return dict(shots=n, saves=k, sv_pct=round(100 * k / n, 1) if n else np.nan,
                ci_lo=round(100 * lo, 1) if n else np.nan, ci_hi=round(100 * hi, 1) if n else np.nan)


def on_target(S):
    return S[S.on_target].copy()


def match_table(S, M):
    OT = on_target(S)
    rows = []
    for (mid, gk), g in OT.groupby(["match_id", "gk"]):
        m = M[M.match_id == mid].iloc[0]
        p = g[g.zone == "7m"]
        rows.append(dict(key=f"{mid}_{gk}", match_id=mid, date=m.date, comp=m.comp, round=m["round"],
                         opponent=m.opponent, venue="home" if m.bar_home else "away",
                         final_bar_opp=f"{m.final_bar}-{m.final_opp}", live=int(bool(m.get("live", False))), gk=gk, **{k: v for k, v in _rate(g).items() if k in ("shots", "saves", "sv_pct")},
                         pen_shots=len(p), pen_saves=int(p.saved.sum()),
                         first_min=round(g.minute.min(), 1), last_min=round(g.minute.max(), 1)))
    return pd.DataFrame(rows).sort_values(["date", "gk"])


def season_table(S):
    OT = on_target(S)
    rows = []
    groups = list(OT.groupby(["comp", "gk"])) + [(("ALL", gk), g) for gk, g in OT.groupby("gk")]
    for (comp, gk), g in groups:
        for subset, sub in [("all", g), ("no7m", g[g.zone != "7m"]), ("7m", g[g.zone == "7m"])]:
            rows.append(dict(key=f"{comp}_{gk}_{subset}", comp=comp, gk=gk, subset=subset,
                             matches=g.match_id.nunique(), **_rate(sub)))
    return pd.DataFrame(rows)


def cohen_h(p1, p2):
    """Cohen's h for two proportions (0-1): 2·asin(√p1) − 2·asin(√p2). About 0.2 small, 0.5 medium, 0.8 large."""
    return 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p2))


def condition_table(S):
    """Save % by condition level, with Cohen's h of each level against the goalkeeper's overall save %,
    and, per condition, Cramér's V and the chi-square test of level × saved."""
    OT = on_target(S)
    rows = []
    for gk_lab, base in [("ALL", OT)] + [(g, OT[OT.gk == g]) for g in GKS]:
        p_all = base.saved.mean()
        for f in FACTORS:
            order = LEVEL_ORDER.get(f, [])
            tab = pd.crosstab(base[f].astype(str), base.saved)
            tab = tab[tab.sum(axis=1) >= 5]   # levels with fewer than 5 shots make the chi-square approximation unreliable
            if tab.shape[0] > 1 and tab.shape[1] > 1:
                chi2, p_chi, _, _ = stats.chi2_contingency(tab, correction=False)
                # bias-corrected Cramér's V (Bergsma 2013): about 0 when there is no association
                nn, (r, c) = tab.values.sum(), tab.shape
                phi2 = max(0.0, chi2 / nn - (r - 1) * (c - 1) / (nn - 1))
                rc, cc = r - (r - 1) ** 2 / (nn - 1), c - (c - 1) ** 2 / (nn - 1)
                V = float(np.sqrt(phi2 / max(min(rc - 1, cc - 1), 1e-9)))
            else:
                p_chi, V = np.nan, np.nan
            for lev, sub in base.groupby(f):
                r = _rate(sub)
                rows.append(dict(key=f"{gk_lab}_{f}_{lev}", gk=gk_lab, factor=f, level=str(lev),
                                 order=order.index(lev) if lev in order else 99, **r,
                                 h_vs_all=round(float(cohen_h(sub.saved.mean(), p_all)), 3),
                                 cramer_v=round(V, 3), p_chi2=round(float(p_chi), 4) if p_chi == p_chi else np.nan))
    return pd.DataFrame(rows).sort_values(["gk", "factor", "order", "level"])


MODEL_FORMULA = ("saved ~ C(gk, Treatment('{ref_gk}')) + C(comp, Treatment('ASOBAL')) + C(zone, Treatment('9m_C'))"
                 " + C(time_band, Treatment('0-10')) + C(diff_band, Treatment('0_to_2')) + C(numbers, Treatment('even'))"
                 " + stint10 + prev_s + gap_long + C(venue, Treatment('away'))")


def model_table(S):
    """Logistic regression of a save on shot zone and game context.

    Shots: on target, known GK, zone in 6m / 9m / wing (7m and unknown zone left out).
    Standard errors are cluster-robust by match.
    """
    M = on_target(S)
    M = M[M.zone_group.isin(["6m", "9m", "wing"]) & M.gk.isin(GKS)].copy()
    M["stint10"] = M.min_in_stint / 10
    M["gap_long"] = (M.gap_prev_s > 180).astype(int)
    M["prev_s"] = M.prev_saved.fillna(0.5)  # first shot after entering: neutral
    # rows the formula cannot use are dropped here, so that the match clusters line up with the fitted rows
    need = ["saved", "gk", "comp", "zone", "time_band", "diff_band", "numbers", "stint10", "prev_s", "gap_long", "venue"]
    dropped = int(M[need].isna().any(axis=1).sum())
    if dropped:
        print(f"model: {dropped} shots left out for missing values")
    M = M.dropna(subset=need)
    fit = smf.glm(MODEL_FORMULA.format(ref_gk=GKS[0]), data=M, family=sm.families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(M.match_id)[0]})
    ci = fit.conf_int()
    out = pd.DataFrame({"term_raw": fit.params.index, "OR": np.exp(fit.params.values),
                        "lo": np.exp(ci[0].values), "hi": np.exp(ci[1].values), "p": fit.pvalues.values})
    out = out[out.term_raw != "Intercept"].copy()

    def code(t):
        import re
        m = re.match(r"C\((\w+), Treatment\('([^']+)'\)\)\[T\.([^\]]+)\]", t)
        if m:
            return f"{m.group(1)}:{m.group(3)}:{m.group(2)}"  # factor:level:reference
        return f"{t}::"
    out["term"] = out.term_raw.map(code)
    out[["OR", "lo", "hi"]] = out[["OR", "lo", "hi"]].round(3)
    out["p"] = out.p.round(4)
    meta = dict(n_shots=int(len(M)), n_matches=int(M.match_id.nunique()))
    return out[["term", "OR", "lo", "hi", "p"]].reset_index(drop=True), meta


def validate(S, M):
    """Compare play-by-play goalkeeper counts with the official box scores."""
    OT = on_target(S)
    rows = []
    for m in M.itertuples():
        for gk, (sv, fc) in (m.official or {}).items():
            g = OT[(OT.match_id == m.match_id) & (OT.gk == gk)]
            rows.append(dict(comp=m.comp, match_id=m.match_id, gk=gk, official_saves=sv, official_faced=fc,
                             pbp_saves=int(g.saved.sum()), pbp_faced=len(g)))
    V = pd.DataFrame(rows)
    V["ok"] = (V.official_saves == V.pbp_saves) & (V.official_faced == V.pbp_faced)
    return V


def prior_table(S, M):
    """Beta prior for the 'estimate' lines: mean = pooled save % of Barça's goalkeepers in each
    competition (ALL = both), strength m = the weakest strength the data allow.

    m is fitted by maximum likelihood of a beta-binomial model over goalkeeper-by-match counts
    (mean fixed at the pooled rate). When matches vary no more than chance alone would, the
    likelihood keeps rising towards an infinitely strong prior, so we use the lower end of the
    95% profile-likelihood interval for all matches pooled, the same m for every competition.
    """
    OT = on_target(S)
    u = OT.groupby(["match_id", "gk"]).agg(k=("saved", "sum"), n=("saved", "size")).reset_index()
    u = u.merge(M[["match_id", "comp"]], on="match_id")

    def nll(logm, k, n, p0):
        m = np.exp(logm)
        return -np.sum(betaln(k + m * p0, n - k + m * (1 - p0)) - betaln(m * p0, m * (1 - p0)))

    grid = np.linspace(np.log(1), np.log(5000), 4000)
    k, n = u.k.values, u.n.values
    p_all = k.sum() / n.sum()
    ll = -np.array([nll(t, k, n, p_all) for t in grid])
    m_lo = float(np.exp(grid[ll >= ll.max() - 1.92].min()))
    m_mle = float(np.exp(minimize_scalar(nll, bounds=(grid[0], grid[-1]), args=(k, n, p_all), method="bounded").x))
    rows = []
    for comp in ["ASOBAL", "CL", "ALL"]:
        sub = u if comp == "ALL" else u[u.comp == comp]
        rows.append(dict(comp=comp, p0=round(100 * sub.k.sum() / sub.n.sum(), 2), m=round(m_lo, 1),
                         m_mle=round(m_mle, 1), units=len(sub), shots=int(sub.n.sum())))
    return pd.DataFrame(rows)


def expected_save(S, ref=None, smooth=5):
    """Expected save probability of each shot on target: the save rate for its shot zone in the same
    competition, from finished matches other than the shot's own (in `ref`, the shots that set the rates;
    by default S itself), pulled toward the competition mean
    by `smooth` shots for zones with few shots. Returns a Series aligned with S (NaN off target)."""
    OT = on_target(S)
    R = on_target(S if ref is None else ref)   # the pool that sets the rates (e.g. several seasons)
    fin = R[~R.live.astype(bool)].assign(zone=lambda d: d.zone.fillna("unknown"))
    tot = fin.groupby(["comp", "zone"]).saved.agg(["sum", "count"])
    own = fin.groupby(["match_id", "comp", "zone"]).saved.agg(["sum", "count"])
    comp = fin.groupby("comp").saved.agg(["sum", "count"])
    out = pd.Series(np.nan, index=S.index)
    for i, r in OT.assign(zone=lambda d: d.zone.fillna("unknown")).iterrows():
        k, n = (tot.loc[(r.comp, r.zone)] if (r.comp, r.zone) in tot.index else (0, 0))
        if (r.match_id, r.comp, r.zone) in own.index:
            o = own.loc[(r.match_id, r.comp, r.zone)]; k, n = k - o["sum"], n - o["count"]
        c = comp.loc[r.comp]
        out[i] = (k + smooth * c["sum"] / c["count"]) / (n + smooth)
    return out


def time_table(S, width=5, boot=2000, seed=1):
    """Saves above expected per 100 shots on target by `width`-minute band of match time, for all goalkeepers
    and each one, in all matches and per competition: match-bootstrap 95% intervals, Cohen's h against the
    expected save rate, and a likelihood-ratio test of the bands with Cohen's w. Needs S.p_exp."""
    OT = on_target(S)
    OT = OT[~OT.live & OT.gk.notna() & OT.p_exp.notna()].copy()
    return pd.DataFrame(_band_rows(OT, "minute", width, ["ALL", "ASOBAL", "CL"], {}, boot, np.random.default_rng(seed)))


def entry_time(S):
    """Minutes since the goalkeeper came on, for each shot on target, and whether he started the match.

    The records do not give the moment of a goalkeeper change, so: the first goalkeeper of a match enters at
    minute 0; a goalkeeper who comes on enters halfway between the last shot his predecessor faced and his own
    first shot. Returns a DataFrame with columns entry_min, min_since_entry, started (aligned with S)."""
    out = pd.DataFrame(index=S.index, columns=["entry_min", "min_since_entry", "started"], dtype=float)
    OT = on_target(S)
    for mid, g in OT.sort_values(["match_id", "minute"], kind="stable").groupby("match_id"):
        prev_gk, prev_t, entry, first = None, None, 0.0, True
        for i, r in g.iterrows():
            if r.gk != prev_gk:
                entry = 0.0 if prev_gk is None else (prev_t + r.minute) / 2
                first = prev_gk is None
                prev_gk = r.gk
            out.loc[i] = [entry, max(0.0, r.minute - entry), float(first)]
            prev_t = r.minute
    return out


def _band_rows(D, col, width, comp_list, extra, boot, rng):
    """Saves above expected per 100 shots by `width`-minute bands of column `col`, all goalkeepers and each,
    with match-bootstrap intervals and a likelihood-ratio test of the bands."""
    nb = 60 // width
    D = D.assign(bin=(D[col].clip(0, 59.99) // width).astype(int))
    rows = []
    for comp in comp_list:
        CS = D if comp == "ALL" else D[D.comp == comp]
        if CS.empty:
            continue
        sub = CS.assign(lo=np.log(CS.p_exp / (1 - CS.p_exp)), saved=CS.saved.astype(int))
        try:
            fam = sm.families.Binomial()
            rhs = " + C(gk)" if sub.gk.nunique() > 1 else ""
            full = smf.glm("saved ~ C(bin)" + rhs, sub, family=fam, offset=sub["lo"]).fit()
            red = smf.glm("saved ~ 1" + rhs, sub, family=fam, offset=sub["lo"]).fit()
            lr = 2 * (full.llf - red.llf)
            p_joint = float(stats.chi2.sf(lr, full.df_model - red.df_model)) if full.df_model > red.df_model else np.nan
            # Cohen's w for the test of the bands, bias-corrected (chi-square minus its df): about 0 with no effect
            w = float(np.sqrt(max(lr - (full.df_model - red.df_model), 0) / len(sub)))
        except Exception as err:
            print("band test failed for", comp, extra, err)
            p_joint, w = np.nan, np.nan
        matches = CS.match_id.unique(); idx = {m: i for i, m in enumerate(matches)}
        for gk in ["ALL"] + GKS:
            G = CS if gk == "ALL" else CS[CS.gk == gk]
            if G.empty:
                continue
            n = np.zeros((len(matches), nb)); k = np.zeros_like(n); e = np.zeros_like(n)
            for (m, b), g in G.groupby(["match_id", "bin"]):
                n[idx[m], b] = len(g); k[idx[m], b] = g.saved.sum(); e[idx[m], b] = g.p_exp.sum()
            d = k - e
            pick = rng.integers(0, len(matches), size=(boot, len(matches)))
            with np.errstate(invalid="ignore", divide="ignore"):
                bn_, bk_, be_ = n[pick].sum(1), k[pick].sum(1), e[pick].sum(1)
                bs = 100 * (bk_ - be_) / bn_
                bh = cohen_h(bk_ / bn_, be_ / bn_)
            for b in range(nb):
                nn = n[:, b].sum()
                if nn == 0:
                    continue
                lo, hi = np.nanpercentile(bs[:, b], [2.5, 97.5])
                hlo, hhi = np.nanpercentile(bh[:, b], [2.5, 97.5])
                okb = ~np.isnan(bs[:, b])
                p_up = float(np.mean(bs[okb, b] > SWC_PTS)) if okb.any() else np.nan     # chance the true difference is a worthwhile gain
                p_down = float(np.mean(bs[okb, b] < -SWC_PTS)) if okb.any() else np.nan  # ... or a worthwhile loss
                h = float(cohen_h(k[:, b].sum() / nn, e[:, b].sum() / nn))
                rows.append(dict(key="_".join([comp, *[str(v) for v in extra.values()], gk, str(b)]), comp=comp, **extra, gk=gk,
                                 bin=b, start=b * width, n=int(nn), saves=int(k[:, b].sum()), expected=round(e[:, b].sum(), 2),
                                 sv_pct=round(100 * k[:, b].sum() / nn, 1), exp_pct=round(100 * e[:, b].sum() / nn, 1),
                                 sax_per100=round(100 * d[:, b].sum() / nn, 1), lo95=round(lo, 1), hi95=round(hi, 1),
                                 p_joint=round(p_joint, 3), h=round(h, 3), h_lo=round(hlo, 3), h_hi=round(hhi, 3),
                                 w=round(w, 3), goals_pm=round(d[:, b].sum() / nn * SHOTS_PER_MATCH, 2),
                                 p_up=round(p_up, 3), p_down=round(p_down, 3)))
    return rows


def elapsed_table(S, width=5, boot=2000, seed=2):
    """Like time_table, but by minutes since the goalkeeper came on (see entry_time); for all stints, for
    goalkeepers who started the match and for those who came on."""
    OT = on_target(S)
    OT = OT[~OT.live & OT.gk.notna() & OT.p_exp.notna()].copy()
    OT = OT.join(entry_time(S)[["min_since_entry", "started"]])
    rng = np.random.default_rng(seed)
    rows = []
    for who, D in [("all", OT), ("start", OT[OT.started == 1]), ("sub", OT[OT.started == 0])]:
        rows += _band_rows(D, "min_since_entry", width, ["ALL", "ASOBAL", "CL"], {"who": who}, boot, rng)
    return pd.DataFrame(rows)


def difficulty_table(S):
    """How hard the shots on target that each goalkeeper faced were, and saves above expected per 100 shots, which
    already allows for that difficulty. Difficulty = the mean expected save probability (save rate for the shot's
    zone and competition among Barça's goalkeepers over the baseline seasons, leaving out the shot's own match),
    with the mix of zones. 95% interval from the binomial spread of the expected probabilities. Rows per
    competition (ALL / ASOBAL / CL) for each goalkeeper and all of them (level=season), and per goalkeeper and
    match (level=match) for the chart. Needs S.p_exp."""
    OT = on_target(S)
    OT = OT[~OT.live.astype(bool) & OT.p_exp.notna()].copy()
    OT["v"] = OT.p_exp * (1 - OT.p_exp)

    def row(g, **k):
        n = len(g); sv = g.saved.sum(); e = g.p_exp.sum(); se = np.sqrt(g.v.sum())
        mix = g.zone_group.value_counts(normalize=True)
        return dict(**k, shots=n, saves=int(sv), sv_pct=round(100 * sv / n, 1), exp_pct=round(100 * e / n, 1),
                    sax100=round(100 * (sv - e) / n, 2), lo95=round(100 * (sv - e - 1.96 * se) / n, 2),
                    hi95=round(100 * (sv - e + 1.96 * se) / n, 2), goals_pm=round((sv - e) / n * SHOTS_PER_MATCH, 2),
                    **{f"mix_{z}": round(100 * mix.get(z, 0), 1) for z in ["6m", "9m", "wing", "7m"]})
    rows = []
    for comp in ["ALL", "ASOBAL", "CL"]:
        for dband in ["ALL", "hard", "medium", "easy"]:
            C_ = OT if comp == "ALL" else OT[OT.comp == comp]
            C_ = C_ if dband == "ALL" else C_[C_.shot_diff == dband]
            for gk, g in [("ALL", C_)] + list(C_.groupby("gk")):
                if len(g):
                    rows.append(row(g, key=f"season_{comp}_{dband}_{gk}", level="season", comp=comp, dband=dband, gk=gk, match_id="", date="", opponent=""))
    for (mid, gk, dband), g in pd.concat([OT.assign(_b="ALL"), OT.assign(_b=OT.shot_diff)]).groupby(["match_id", "gk", "_b"]):
        rows.append(row(g, key=f"match_{mid}_{gk}_{dband}", level="match", comp=g.comp.iloc[0], dband=dband, gk=gk, match_id=mid,
                        date=g.date.iloc[0], opponent=g.opponent.iloc[0]))
    return pd.DataFrame(rows)


def difficulty_cuts(p_exp):
    """Cut points that split shots on target in thirds by expected save probability (hard / medium / easy)."""
    return tuple(float(x) for x in np.quantile(pd.Series(p_exp).dropna(), [1 / 3, 2 / 3]))


def shot_difficulty(p_exp, cuts):
    """hard (expected save probability up to the lower cut), easy (above the upper cut), else medium."""
    return pd.Series(np.select([p_exp <= cuts[0], p_exp > cuts[1]], ["hard", "easy"], "medium"), index=p_exp.index).where(p_exp.notna())


def shooter_adjust(S, log=print):
    """Adjust each shot's zone expectation (S.p_exp, Barça baseline) for who took it, with the all-teams dashboard's
    shooter figures: its position effects (centred, so an unrecorded position adds nothing) and the shooter's
    finishing against every team except Barça (goals − expected goals per shot, shrunk), scaled by the all-teams
    regression coefficient. Only the size of each adjustment is borrowed; the baseline stays Barça's. Returns the
    adjusted probability (Series aligned with S) and a note; on any failure, the zone expectation unchanged."""
    import io
    import json
    import os
    import requests
    from . import config as C
    try:
        local = os.environ.get("LEAGUE_DATA_DIR")
        if local:
            coef = json.loads(open(os.path.join(local, "shooter_coef.json")).read())
            fin = pd.read_csv(os.path.join(local, "shooter_vs_BAR.csv"))
        else:
            coef = requests.get(C.LEAGUE_DATA_URL + "shooter_coef.json", timeout=60).json()
            fin = pd.read_csv(io.StringIO(requests.get(C.LEAGUE_DATA_URL + "shooter_vs_BAR.csv", timeout=60).text))
    except Exception as e:
        log(f"shooter adjustment: all-teams figures not available ({e}); zone expectation kept")
        return S.p_exp, "zone only"
    key = {(c, o, s_): f for c, o, s_, f in zip(fin.comp, fin.opp_name, fin.shooter, fin.fin)}
    f = pd.Series([key.get((c, o, s_), 0.0) for c, o, s_ in zip(S.comp, S.opponent, S.shooter)], index=S.index)
    pos = S.shooter_pos.map(coef["pos"]).fillna(0.0)
    lo = np.log(S.p_exp / (1 - S.p_exp))
    p = 1 / (1 + np.exp(-(lo + pos + coef["sq"] * f)))
    ot = S.on_target & S.p_exp.notna()
    matched = float(((f != 0) & ot).sum() / max(ot.sum(), 1))
    log(f"shooter adjustment: {matched:.1%} of shots on target matched a shooter in the all-teams figures")
    return p.where(S.p_exp.notna()), f"position + finishing ({matched:.0%} of shooters matched)"
