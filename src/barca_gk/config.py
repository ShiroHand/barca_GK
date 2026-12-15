"""Season-level settings. Change these when a new season starts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"          # cached downloads (one file per match)
PROCESSED = ROOT / "data" / "processed"  # analysis tables (CSV)
DASH_DATA = ROOT / "dashboard" / "data"  # compact CSVs uploaded to the dashboard

# --- EHF Champions League -------------------------------------------------
EHF_SEASON = "2026-27"
EHF_CLUB_ID = "caQUSFvFaPlT7EN8zrPZaA"  # Barça on ehfcl.eurohandball.com
EHF_CLUB_URL = f"https://ehfcl.eurohandball.com/men/{EHF_SEASON}/clubs/details/{EHF_CLUB_ID}/Bar%C3%A7a/"
EHF_TICKER = "https://ticker.ehfcl.com//TickerData"
EHF_DETAILS = "https://ehfcl.eurohandball.com/umbraco/api/matchdetailapi/GetMatchDetails?matchId={mid}&culture=en-US&contentId=138650"

# --- Liga ASOBAL ----------------------------------------------------------
ASOBAL_TEAM = "BAR"
ASOBAL_ROUNDS = 30                      # regular-season rounds to scan
ASOBAL_RESULTS = "https://asobal.es/liga/resultados/{j}/"
ASOBAL_MATCH = "https://asobal.es/estadisticas/{pid}/"

# Barça goalkeepers: spelling variants -> display name
GK_NAMES = {"hernandez": "Hernández", "hallgrimsson": "Hallgrímsson", "novakovic": "Novaković", "nielsen": "Nielsen", "saric": "Saric"}

HEADERS = {"User-Agent": "Mozilla/5.0 (barca-gk research script)"}

# Pause after every request to the official sites, to keep the load on them low.
POLITE_DELAY = 1.5

# ASOBAL keeps no results pages for past seasons, but their match pages stay online under consecutive ids.
# None = find the current season's matches from the results pages.
ASOBAL_IDS = None
SEASON = EHF_SEASON
PAST_SEASONS = {
    # 30 rounds x 8 matches; round 1 = 35405364, round 30 ends at 35405603 (checked on asobal.es)
    "2025-26": {"asobal_ids": range(35405364, 35405604)},
}


# Seasons whose shots together set the expected save rates (zone x competition), so that
# "saves above expected" means the same in every season. Each shot's own match is left out.
EXPECTED_POOL = ["2026-27", "2025-26"]
CURRENT_SEASON = SEASON


def processed_dir(season):
    """Folder with a season's analysis tables (the current season's is data/processed)."""
    return ROOT / "data" / "processed" if season == CURRENT_SEASON else ROOT / "data" / season / "processed"


def set_season(season):
    """Point downloads and outputs at another season. Past seasons get their own folders under data/<season>/,
    so the current season's files and the dashboard data are never touched."""
    global SEASON, EHF_SEASON, EHF_CLUB_URL, ASOBAL_IDS, RAW, PROCESSED, DASH_DATA
    if season == SEASON:
        return
    if season not in PAST_SEASONS:
        raise SystemExit(f"unknown season {season}; known: {', '.join([SEASON, *PAST_SEASONS])}")
    SEASON = EHF_SEASON = season
    EHF_CLUB_URL = f"https://ehfcl.eurohandball.com/men/{EHF_SEASON}/clubs/details/{EHF_CLUB_ID}/Bar%C3%A7a/"
    ASOBAL_IDS = PAST_SEASONS[season]["asobal_ids"]
    base = ROOT / "data" / season
    RAW, PROCESSED, DASH_DATA = base / "raw", base / "processed", base / "tables"

# Shooter adjustment, current season only: borrowed from the all-teams dashboard (ShiroHand/26-27_gk_escl), which
# rates each shooter's finishing against every team except Barça. Read from a local copy if LEAGUE_DATA_DIR is
# set, else from GitHub. Seasons without all-teams data keep the zone-only expectation.
LEAGUE_DATA_URL = "https://raw.githubusercontent.com/ShiroHand/26-27_gk_escl/main/dashboard/data/"
SHOOTER_ADJUST_SEASONS = ["2026-27"]
