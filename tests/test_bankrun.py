import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bankrun_radar.fdic import load_cached
from bankrun_radar.scoring import score, components, band, WEIGHTS
from bankrun_radar.simulate import waterfall, balance_from_record, replay
from bankrun_radar.report import score_all
from bankrun_radar.registry import BANKS

DATA = Path(__file__).resolve().parent.parent / "data"
RECORDS = load_cached(DATA)
SVB = RECORDS[(24735, "20221231")]
SVB_BASE = RECORDS[(24735, "20211231")]

def test_cached_svb_is_real_fdic_numbers():
    # FDIC Call Report, Silicon Valley Bank, 31 Dec 2022 ($ thousands)
    assert SVB["ASSET"] == 209026000
    assert SVB["DEP"] == 175378000
    assert SVB["DEPUNINS"] == 151592000

def test_cache_covers_failed_and_peers():
    assert len(RECORDS) >= 80
    for cert in (24735, 57053, 59017, 628, 3510):
        assert (cert, "20221231") in RECORDS

def test_weights_sum_to_one():
    assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9

def test_all_components_within_bounds():
    for name, cert, _ in BANKS:
        rec = RECORDS.get((cert, "20221231"))
        if not rec: continue
        c, _ = components(rec, RECORDS.get((cert, "20211231")))
        for v in c.values():
            if v is not None: assert 0.0 <= v <= 100.0, (name, c)

def test_all_scores_within_bounds():
    for row in score_all(RECORDS):
        assert 0.0 <= row["score"] <= 100.0

def test_band_thresholds():
    assert band(85) == "CRITICAL" and band(60) == "HIGH"
    assert band(45) == "ELEVATED" and band(10) == "LOW"

def test_uninsured_component_monotonic():
    base = dict(SVB)
    lo = dict(base, DEPUNINS=int(SVB["DEP"] * 0.2))
    hi = dict(base, DEPUNINS=int(SVB["DEP"] * 0.9))
    assert components(hi, SVB_BASE)[0]["uninsured_share"] > components(lo, SVB_BASE)[0]["uninsured_share"]

def test_svb_uninsured_share_above_80pct():
    s = score(SVB, SVB_BASE)
    assert s["metrics"]["uninsured_share_pct"] > 80

def test_svb_flagged_at_least_high():
    assert score(SVB, SVB_BASE)["score"] >= 55

def test_svb_scores_above_jpmorgan():
    jpm = score(RECORDS[(628, "20221231")], RECORDS[(628, "20211231")])
    assert score(SVB, SVB_BASE)["score"] > jpm["score"]

def test_failed_banks_outscore_money_centre_median():
    rows = score_all(RECORDS)
    failed = [r["score"] for r in rows if r["failed"]]
    big = [r["score"] for r in rows if r["cert"] in (628, 3510, 3511, 7213)]
    assert min(failed) > sorted(big)[len(big) // 2]

def test_waterfall_conservation():
    bal = {"cash": 10_000, "afs": 20_000, "htm": 50_000, "equity": 8_000}
    r = waterfall(bal, 25_000, borrowing_capacity=5_000)
    met = r["cash"] + r["afs_proceeds"] + r["borrowing"] + r["htm_proceeds"]
    assert abs(met + r["shortfall"] - 25_000) < 1e-6
    assert r["met"]

def test_waterfall_cash_only_no_losses():
    bal = {"cash": 10_000, "afs": 20_000, "htm": 50_000, "equity": 8_000}
    r = waterfall(bal, 4_000)
    assert r["losses_crystallised"] == 0 and r["equity_after"] == 8_000

def test_waterfall_htm_sale_wipes_thin_equity():
    bal = {"cash": 0, "afs": 0, "htm": 100_000, "equity": 5_000}
    r = waterfall(bal, 40_000, htm_discount=0.17)
    assert r["equity_wiped"] and r["equity_after"] < 0

def test_waterfall_shortfall_when_assets_exhausted():
    bal = {"cash": 1_000, "afs": 1_000, "htm": 1_000, "equity": 500}
    r = waterfall(bal, 1_000_000)
    assert r["shortfall"] > 0 and not r["met"]

def test_svb_balance_from_real_record():
    bal = balance_from_record(SVB)
    assert bal["cash"] == 12511000 and bal["equity"] == 15456000
    assert bal["htm"] == SVB["SC"] - SVB["SCAF"]  # HTM proxy derivation

def test_svb_replay_equity_wiped_within_scenario():
    rows = replay(SVB, [42_000_000, 60_000_000, 40_000_000],
                  borrowing_capacity=20_000_000)
    assert any(r["equity_wiped"] for r in rows)
    assert rows[0]["cash"] == 12511000  # day 1 drains all cash first
