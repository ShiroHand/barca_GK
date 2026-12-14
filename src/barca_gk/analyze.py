"""Summaries, save rates by condition, and the logistic model."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from scipy.optimize import minimize_scalar
from scipy.special import betaln
import statsmodels.formula.api as smf

GKS = ["Hernández", "Hallgrímsson", "Novaković"]

FACTORS = ["zone", "zone_group", "shooter_pos", "time_band", "diff_band", "numbers", "stint_band",
           "shot_in_stint_band", "prev_band", "gap_band", "venue", "comp"]
LEVEL_ORDER = {
    "zone": ["6m_L", "6m_C", "6m_R", "9m_L", "9m_C", "9m_R", "wing_L", "wing_R", "7m", "own_half"],
    "zone_group": ["6m", "9m", "wing", "7m", "own", "unknown"],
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


def condition_table(S):
    OT = on_target(S)
    rows = []
    for gk_lab, base in [("ALL", OT)] + [(g, OT[OT.gk == g]) for g in GKS]:
        for f in FACTORS:
            order = LEVEL_ORDER.get(f, [])
            for lev, sub in base.groupby(f):
                rows.append(dict(key=f"{gk_lab}_{f}_{lev}", gk=gk_lab, factor=f, level=str(lev),
                                 order=order.index(lev) if lev in order else 99, **_rate(sub)))
    return pd.DataFrame(rows).sort_values(["gk", "factor", "order", "level"])


MODEL_FORMULA = ("saved ~ C(gk, Treatment('Hernández')) + C(comp, Treatment('ASOBAL')) + C(zone, Treatment('9m_C'))"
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
    fit = smf.glm(MODEL_FORMULA, data=M, family=sm.families.Binomial()).fit(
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


def expected_save(S, smooth=5):
    """Expected save probability of each shot on target: the save rate for its shot zone in the same
    competition, from finished matches other than the shot's own, pulled toward the competition mean
    by `smooth` shots for zones with few shots. Returns a Series aligned with S (NaN off target)."""
    OT = on_target(S)
    fin = OT[~OT.live].assign(zone=lambda d: d.zone.fillna("unknown"))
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
    """Saves above expected per 100 shots on target, by `width`-minute band, for all goalkeepers and each one,
    in all matches and per competition. 95% intervals bootstrap whole matches. Also a joint Wald test of the
    bands (logistic model with the expected save as offset and goalkeeper as a factor, clustered by match).
    Needs S.p_exp (see expected_save)."""
    OT = on_target(S)
    OT = OT[~OT.live & OT.gk.notna() & OT.p_exp.notna()].copy()
    nb = 60 // width
    OT["bin"] = (OT.minute.clip(0, 59.99) // width).astype(int)
    rng = np.random.default_rng(seed)
    rows = []
    for comp in ["ALL", "ASOBAL", "CL"]:
        CS = OT if comp == "ALL" else OT[OT.comp == comp]
        if CS.empty:
            continue
        sub = CS.assign(lo=np.log(CS.p_exp / (1 - CS.p_exp)), saved=CS.saved.astype(int))
        # likelihood-ratio test of the bands (a clustered Wald test with this many bands and few matches is
        # overconfident; within-match dependence was not detectable, see the README)
        try:
            fam = sm.families.Binomial()
            full = smf.glm("saved ~ C(bin) + C(gk)", sub, family=fam, offset=sub["lo"]).fit()
            red = smf.glm("saved ~ C(gk)", sub, family=fam, offset=sub["lo"]).fit()
            p_joint = float(stats.chi2.sf(2 * (full.llf - red.llf), full.df_model - red.df_model))
        except Exception as err:
            print("time_table: test failed for", comp, err)
            p_joint = np.nan
        matches = CS.match_id.unique()
        for gk in ["ALL"] + GKS:
            G = CS if gk == "ALL" else CS[CS.gk == gk]
            if G.empty:
                continue
            # per match x bin sums, then resample matches
            idx = {m: i for i, m in enumerate(matches)}
            n = np.zeros((len(matches), nb)); d = np.zeros((len(matches), nb)); k = np.zeros((len(matches), nb)); e = np.zeros((len(matches), nb))
            for (m, b), g in G.groupby(["match_id", "bin"]):
                i = idx[m]; n[i, b] = len(g); k[i, b] = g.saved.sum(); e[i, b] = g.p_exp.sum()
            d = k - e
            pick = rng.integers(0, len(matches), size=(boot, len(matches)))
            bn, bd = n[pick].sum(1), d[pick].sum(1)
            with np.errstate(invalid="ignore", divide="ignore"):
                bs = 100 * bd / bn
            for b in range(nb):
                nn = n[:, b].sum()
                if nn == 0:
                    continue
                lo, hi = np.nanpercentile(bs[:, b], [2.5, 97.5])
                rows.append(dict(key=f"{comp}_{gk}_{b}", comp=comp, gk=gk, bin=b, start=b * width, n=int(nn),
                                 saves=int(k[:, b].sum()), expected=round(e[:, b].sum(), 2),
                                 sv_pct=round(100 * k[:, b].sum() / nn, 1), exp_pct=round(100 * e[:, b].sum() / nn, 1),
                                 sax_per100=round(100 * d[:, b].sum() / nn, 1), lo95=round(lo, 1), hi95=round(hi, 1),
                                 p_joint=round(p_joint, 3)))
    return pd.DataFrame(rows)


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
            p_joint = float(stats.chi2.sf(2 * (full.llf - red.llf), full.df_model - red.df_model)) if full.df_model > red.df_model else np.nan
        except Exception as err:
            print("band test failed for", comp, extra, err)
            p_joint = np.nan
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
                bs = 100 * d[pick].sum(1) / n[pick].sum(1)
            for b in range(nb):
                nn = n[:, b].sum()
                if nn == 0:
                    continue
                lo, hi = np.nanpercentile(bs[:, b], [2.5, 97.5])
                rows.append(dict(key="_".join([comp, *[str(v) for v in extra.values()], gk, str(b)]), comp=comp, **extra, gk=gk,
                                 bin=b, start=b * width, n=int(nn), saves=int(k[:, b].sum()), expected=round(e[:, b].sum(), 2),
                                 sv_pct=round(100 * k[:, b].sum() / nn, 1), exp_pct=round(100 * e[:, b].sum() / nn, 1),
                                 sax_per100=round(100 * d[:, b].sum() / nn, 1), lo95=round(lo, 1), hi95=round(hi, 1),
                                 p_joint=round(p_joint, 3)))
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
