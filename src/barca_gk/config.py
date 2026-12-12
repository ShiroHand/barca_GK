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
GK_NAMES = {"hernandez": "Hernández", "hallgrimsson": "Hallgrímsson", "novakovic": "Novaković"}

HEADERS = {"User-Agent": "Mozilla/5.0 (barca-gk research script)"}
