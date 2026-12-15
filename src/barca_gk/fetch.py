"""Download play-by-play and box scores.

Finished matches are cached in data/raw and not fetched again. A match in progress is saved too,
listed in data/raw/<source>/_live.json, and fetched again on every run until it has finished.
"""
import json
import re
import time

import requests

from . import config as C


def _live(out):
    f = out / "_live.json"
    return set(json.loads(f.read_text())) if f.exists() else set()


def _save_live(out, ids):
    (out / "_live.json").write_text(json.dumps(sorted(ids)))


def live_ids():
    """Ids of matches saved while still in progress (both sources)."""
    return _live(C.RAW / "ehf") | _live(C.RAW / "asobal")


def _get(url, **kw):
    """GET with the polite pause after every request (also after a failed one)."""
    try:
        r = requests.get(url, headers=C.HEADERS, timeout=60, **kw)
    finally:
        time.sleep(C.POLITE_DELAY)
    r.raise_for_status()
    return r


# ---------------------------------------------------------------- EHF CL
def ehf_match_ids():
    """Barça match ids for the season, read from the club page on ehfcl.eurohandball.com."""
    html = _get(C.EHF_CLUB_URL).text
    return sorted(set(re.findall(rf"/men/{C.EHF_SEASON}/matches/details/(\d{{15}})/", html)))


def _ehf_actions(d):
    ev = d.get("events")
    if isinstance(ev, list):
        ev = ev[0] if ev else None
    acts = ((ev or {}).get("actions") or {})
    return acts.get("action", []) if isinstance(acts, dict) else []


def fetch_ehf(force=False, log=print):
    out = C.RAW / "ehf"
    out.mkdir(parents=True, exist_ok=True)
    new, live = [], _live(out)
    for mid in ehf_match_ids():
        f = out / f"{mid}.json"
        if f.exists() and mid not in live and not force:
            continue
        r = requests.post(C.EHF_TICKER, data={"matchID": mid, "shortKeys": "false"},
                          headers={**C.HEADERS, "X-Requested-With": "XMLHttpRequest",
                                   "Referer": f"https://ticker.ehfcl.com/{mid}"}, timeout=60)
        time.sleep(C.POLITE_DELAY)
        r.raise_for_status()
        d = r.json()
        acts = _ehf_actions(d)
        finished = any(a.get("action") == "ENDP" and a.get("period") in ("H2", "E2", "PS") for a in acts)
        started = any(a.get("action") == "SHOT" for a in acts)
        if not finished and not started:
            log(f"EHF {mid}: not started yet, skipped")
            continue
        det = _get(C.EHF_DETAILS.format(mid=mid)).json()
        d["_details"] = det.get("matchDetails", {}).get("details")
        f.write_text(json.dumps(d, ensure_ascii=False))
        new.append(mid)
        if finished:
            live.discard(mid)
            log(f"EHF {mid}: saved")
        else:
            live.add(mid)
            log(f"EHF {mid}: in progress, saved as live")
    _save_live(out, live)
    return new


# ---------------------------------------------------------------- ASOBAL
def _asobal_vars(html):
    keys = ["par", "sloc", "svis", "eloc", "evis", "com", "jor"]
    v = {}
    for k in keys:
        m = re.search(rf'var {k} = "([^"]*)"', html)
        v[k] = m.group(1) if m else None
    return v


def asobal_match_ids(log=print):
    """Match ids of every round, read from the official results pages; Barça's are picked later.
    For a past season, the ids are a known range (the results pages show only the current season)."""
    if C.ASOBAL_IDS is not None:
        return {str(pid): None for pid in C.ASOBAL_IDS}
    ids = {}
    for j in range(1, C.ASOBAL_ROUNDS + 1):
        try:
            html = _get(C.ASOBAL_RESULTS.format(j=j)).text
        except requests.HTTPError:
            continue
        for pid in sorted(set(re.findall(r"\b(354\d{5})\b", html))):
            ids[pid] = j
    return ids


def fetch_asobal(force=False, log=print):
    out = C.RAW / "asobal"
    out.mkdir(parents=True, exist_ok=True)
    known_other = out / "_not_barca.json"
    skip = set(json.loads(known_other.read_text())) if known_other.exists() else set()
    new, live = [], _live(out)
    for pid, j in asobal_match_ids(log).items():
        if pid in skip or ((out / f"{pid}_acc.html").exists() and pid not in live and not force):
            continue
        page = _get(C.ASOBAL_MATCH.format(pid=pid)).content
        v = _asobal_vars(page.decode("latin-1"))
        if v["par"] is None:
            continue
        if C.ASOBAL_TEAM not in (v["sloc"], v["svis"]):
            skip.add(pid)
            continue
        # The page says "Partido finalizado" once the match is over; before that the play-by-play and stats are partial.
        finished = b"Partido finalizado" in page
        q = f"?par={v['par']}&idi=esp&sloc={v['sloc']}&svis={v['svis']}&com={v['com']}&jor={v['jor']}"
        acc = _get("https://asobal.es/estacciones/" + q).content
        res = _get("https://asobal.es/estestadisticasresumen/" + q).content
        if b"Paradas" not in res or b"<h5" not in acc:
            log(f"ASOBAL {pid} (J{v['jor']}): not started yet, skipped")
            continue
        (out / f"{pid}_page.html").write_bytes(page)
        (out / f"{pid}_acc.html").write_bytes(acc)
        (out / f"{pid}_res.html").write_bytes(res)
        new.append(pid)
        if finished:
            live.discard(pid)
            log(f"ASOBAL {pid} (J{v['jor']}): saved")
        else:
            live.add(pid)
            log(f"ASOBAL {pid} (J{v['jor']}): in progress, saved as live")
    known_other.write_text(json.dumps(sorted(skip)))
    _save_live(out, live)
    return new
