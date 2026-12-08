"""One-command run:
    python -m bankrun_radar            # score from cached FDIC data, write output/
    python -m bankrun_radar --fetch    # refresh data/ from the FDIC API first
"""
import argparse, json
from pathlib import Path
from .fdic import fetch_all, load_cached
from .report import write_outputs

ROOT = Path(__file__).resolve().parent.parent

def main(argv=None):
    ap = argparse.ArgumentParser(prog="bankrun-radar")
    ap.add_argument("--fetch", action="store_true", help="refresh cached FDIC data first")
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--out", default=str(ROOT / "output"))
    args = ap.parse_args(argv)
    fetched_on = "cached"
    if args.fetch:
        import datetime
        m = fetch_all(args.data); m["fetched_on"] = datetime.date.today().isoformat()
        Path(args.data, "manifest.json").write_text(json.dumps(m, indent=1))
        fetched_on = m["fetched_on"]
    else:
        mp = Path(args.data, "manifest.json")
        if mp.exists(): fetched_on = json.loads(mp.read_text()).get("fetched_on", "cached")
    records = load_cached(args.data)
    rows, scen = write_outputs(records, args.out, fetched_on)
    print(f"Scored {len(rows)} banks on Dec-2022 Call Reports:")
    for r in rows:
        print(f"  {r['score']:5.1f}  {r['band']:<9} {r['bank']}{'  [FAILED 2023]' if r['failed'] else ''}")
    wiped = next((r for r in scen if r["equity_wiped"]), None)
    print(f"SVB replay: equity wiped on day {wiped['day']}" if wiped else
          "SVB replay: equity survived the 3-day scenario (see output/report.md)")
    print(f"Wrote {args.out}/report.md, scores.csv, charts/run_risk_scores.svg")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
