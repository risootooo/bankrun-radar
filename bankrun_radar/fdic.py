"""Fetch real Call Report data from the free public FDIC BankFind
Suite API (https://api.fdic.gov/banks). No API key is required for
these endpoints. Responses are cached as JSON under data/ so every
result in this repo is reproducible offline.
"""
import json, time, urllib.parse, urllib.request
from pathlib import Path
from .registry import BANKS, QUARTERS

API = "https://api.fdic.gov/banks"
# Every field below was probed live against the API; fields that the
# Financials endpoint does not return are listed in README > Data notes.
FIELDS = [
    "ASSET", "DEP", "EQ", "DEPUNINS", "DEPINS", "LIAB", "CHBAL",
    "SC", "SCAF", "SCUS", "SCMUNI", "SCAGE", "FREPO", "OTHBOR",
    "LNLSNET", "LNLSGRS", "LNATRES", "LNRE", "LNRECONS", "LNREMULT",
    "LNRENRES", "LNCI", "LNCON", "COREDEP", "EQV", "IDT1CER",
    "RBCT1J", "RBCRWAJ", "NIMY", "ROA", "IGLSEC",
]

def _get(path, params):
    url = f"{API}/{path}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "bankrun-radar/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r), url

def fetch_bank(cert, repdte):
    payload, url = _get("Financials", {
        "filters": f"CERT:{cert} AND REPDTE:{repdte}",
        "fields": ",".join(FIELDS), "format": "json", "limit": "5"})
    rows = payload.get("data", [])
    return (rows[0]["data"] if rows else None), url

def fetch_all(data_dir):
    data_dir = Path(data_dir); data_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"source": "FDIC BankFind Suite API - Financials (Call Reports)",
                "api_base": API, "fields": FIELDS, "records": []}
    for name, cert, failed in BANKS:
        for q in QUARTERS:
            rec, url = fetch_bank(cert, q)
            if rec is None:
                manifest["records"].append({"cert": cert, "repdte": q, "found": False})
                continue
            rec["_BANK_NAME"] = name; rec["_CERT"] = cert
            rec["_FAILED"] = failed; rec["_REPDTE"] = q
            out = data_dir / f"cert{cert}_{q}.json"
            out.write_text(json.dumps({"source_url": url, "record": rec}, indent=1))
            manifest["records"].append({"cert": cert, "repdte": q, "found": True,
                                         "file": out.name})
            time.sleep(0.15)
    return manifest

def load_cached(data_dir):
    """Return {(cert, repdte): record} from cached JSON files."""
    out = {}
    for p in sorted(Path(data_dir).glob("cert*_*.json")):
        rec = json.loads(p.read_text())["record"]
        out[(rec["_CERT"], rec["_REPDTE"])] = rec
    return out
