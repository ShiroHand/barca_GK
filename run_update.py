"""Update everything: download new matches, rebuild the shot table, recompute the analysis.

    python run_update.py            # fetch new matches (a match in progress too), then rebuild
    python run_update.py --no-fetch # rebuild from the cached files only
    python run_update.py --refetch  # download every match again
    python run_update.py --season 2025-26  # a past season, into data/2025-26/ (dashboard data untouched)
"""
import argparse

import pandas as pd
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from barca_gk import analyze, config as C, fetch, parse  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--refetch", action="store_true")
    ap.add_argument("--season", default=C.SEASON)
    a = ap.parse_args()
    C.set_season(a.season)

    if not a.no_fetch:
        new = fetch.fetch_ehf(force=a.refetch) + fetch.fetch_asobal(force=a.refetch)
        print(f"new matches downloaded: {len(new)}")

    S, M = parse.build()
    # A match whose official box score has no goalkeeper figures was not logged in full (EHF left out the saves
    # and misses of one 2025-26 match); it cannot be checked or used for goalkeeping, so leave it out.
    no_box = M[M.official.apply(lambda o: not isinstance(o, dict) or not o)]
    for _, r in no_box.iterrows():
        print(f"left out {r.comp} {r.match_id} {r.date} {r.opponent}: no goalkeeper figures in the official box score")
    S, M = S[~S.match_id.isin(no_box.match_id)].copy(), M[~M.match_id.isin(no_box.match_id)].copy()
    # A match still in progress shows in the per-match views; season tables, conditions and the model
    # use finished matches only.
    SF, MF = S[~S.live].copy(), M[~M.live].copy()
    # the season's goalkeepers, most shots faced first (the first is the model's reference)
    analyze.GKS = list(analyze.on_target(SF).gk.value_counts().index)
    print("goalkeepers:", analyze.GKS)
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    C.DASH_DATA.mkdir(parents=True, exist_ok=True)

    V = analyze.validate(SF, MF)
    V.to_csv(C.PROCESSED / "validation_vs_official.csv", index=False)
    S.to_csv(C.PROCESSED / "shots_against_barca.csv", index=False)
    M.drop(columns=["official"]).to_csv(C.PROCESSED / "matches.csv", index=False)

    mt = analyze.match_table(S, M)
    se = analyze.season_table(SF)
    # condition table: built below, once shot difficulty is known
    mo, meta = analyze.model_table(SF)
    pr = analyze.prior_table(SF, MF)
    # expected saves from the shots of every season in the common pool (this season's as built now)
    pool = [S]
    for season in C.EXPECTED_POOL:
        f = C.processed_dir(season) / "shots_against_barca.csv"
        if season != C.SEASON and f.exists():
            pool.append(pd.read_csv(f, dtype={"match_id": str}, low_memory=False))
        elif season != C.SEASON:
            print(f"expected saves: {season} not built yet, left out of the pool")
    ref = pd.concat(pool, ignore_index=True)
    print("expected saves: pool of", ", ".join(sorted({C.SEASON, *[s for s in C.EXPECTED_POOL if C.processed_dir(s).joinpath('shots_against_barca.csv').exists()]})))
    S["p_exp"] = analyze.expected_save(S, ref)
    S["p_zone"] = S["p_exp"]
    adj_note = "zone only"
    if C.SEASON in C.SHOOTER_ADJUST_SEASONS:
        S["p_exp"], adj_note = analyze.shooter_adjust(S)
    # shot difficulty: thirds of the baseline pool's shots on target by expected save probability (same cut points every season)
    ref_ot = analyze.on_target(ref)
    ref_ot = ref_ot[~ref_ot.live.astype(bool)]
    cuts = analyze.difficulty_cuts(analyze.expected_save(ref_ot, ref).dropna())
    S["shot_diff"] = analyze.shot_difficulty(S.p_exp, cuts)
    print("shot difficulty cut points (expected save %):", [round(100 * c, 1) for c in cuts])
    co = analyze.condition_table(S[~S.live].copy())   # after shot_diff, which is one of its conditions
    tt = analyze.time_table(S)
    et = analyze.elapsed_table(S)
    mo["n_shots"], mo["n_matches"] = meta["n_shots"], meta["n_matches"]
    dt = analyze.difficulty_table(S)
    for name, df in [("gk_match", mt), ("gk_season", se), ("conditions", co), ("model", mo), ("prior", pr), ("time_sax", tt), ("elapsed_sax", et), ("difficulty", dt)]:
        df.to_csv(C.PROCESSED / f"{name}.csv", index=False)
        df.to_csv(C.DASH_DATA / f"{name}.csv", index=False)

    # compact shot file for the dashboard's timeline
    cols = ["match_id", "comp", "date", "opponent", "venue", "minute", "bar_score", "opp_before", "numbers",
            "shooter", "shooter_pos", "zone", "zone_group", "shot_diff", "result", "on_target", "saved", "gk", "gk_src", "live"]
    sh = S[cols].copy()
    sh["on_target"] = sh.on_target.astype(int)
    sh["live"] = sh.live.astype(int)
    sh["p_exp"] = S.loc[sh.index, "p_exp"].round(4)
    sh["p_zone"] = S.loc[sh.index, "p_zone"].round(4)
    sh["minute"] = sh.minute.round(2)
    sh.to_csv(C.DASH_DATA / "shots.csv", index=False)

    summary = dict(
        matches={c: int((MF.comp == c).sum()) for c in ["ASOBAL", "CL"]},
        last_match=str(MF.date.max()),
        left_out=no_box[["match_id", "comp", "date", "opponent"]].astype(str).to_dict("records"),
        live_matches=M.loc[M.live, ["match_id", "comp", "date", "opponent"]].astype(str).to_dict("records"),
        on_target_shots=int(SF.on_target.sum()),
        model=meta,
        expected=adj_note,
        validation_mismatches=V.loc[~V.ok].to_dict("records"),
    )
    (C.DASH_DATA / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
