"""Report + CSV + SVG chart generation (stdlib only, no dependencies)."""
import csv, json
from pathlib import Path
from .registry import BANKS, PRIMARY_QUARTER, BASELINE_QUARTER
from .scoring import score
from .simulate import replay, balance_from_record

def score_all(records):
    rows = []
    for name, cert, failed in BANKS:
        now = records.get((cert, PRIMARY_QUARTER))
        if not now: continue
        base = records.get((cert, BASELINE_QUARTER))
        s = score(now, base)
        rows.append({"bank": name, "cert": cert, "failed": failed,
                     "assets_bn": round((now.get("ASSET") or 0) / 1e6, 1),
                     "deposits_bn": round((now.get("DEP") or 0) / 1e6, 1), **s})
    return sorted(rows, key=lambda r: -r["score"])

def bar_chart_svg(rows, path, title="Run-Risk Score by bank (Dec 2022 Call Reports)"):
    w, row_h, top = 880, 26, 34
    h = top + row_h * len(rows) + 10
    colours = {"CRITICAL": "#c0392b", "HIGH": "#e67e22", "ELEVATED": "#d4ac0d", "LOW": "#229954"}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">',
             f'<text x="8" y="20" font-family="sans-serif" font-size="15" font-weight="bold">{title}</text>']
    for i, r in enumerate(rows):
        y = top + i * row_h
        parts.append(f'<text x="8" y="{y+15}" font-family="sans-serif" font-size="11">{r["bank"]}</text>')
        parts.append(f'<rect x="230" y="{y+3}" width="{r["score"]*5.8:.0f}" height="14" fill="{colours[r["band"]]}"/>')
        parts.append(f'<text x="{238 + r["score"]*5.8:.0f}" y="{y+15}" font-family="sans-serif" font-size="11">{r["score"]} {r["band"]}</text>')
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts))

def write_outputs(records, out_dir, fetched_on="cached"):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "charts").mkdir(exist_ok=True)
    rows = score_all(records)
    with open(out / "scores.csv", "w", newline="") as f:
        wcsv = csv.writer(f)
        wcsv.writerow(["bank", "cert", "failed_2023", "assets_bn", "deposits_bn",
                       "run_risk_score", "band", "uninsured_share_pct",
                       "htm_proxy_to_equity_x", "cash_plus_afs_to_deposits_pct",
                       "cre_to_tier1_plus_reserves_pct", "cet1_pct",
                       "deposit_growth_yoy_pct"])
        for r in rows:
            m = r["metrics"]
            wcsv.writerow([r["bank"], r["cert"], bool(r["failed"]), r["assets_bn"],
                           r["deposits_bn"], r["score"], r["band"],
                           m["uninsured_share_pct"], m["htm_proxy_to_equity_x"],
                           m["cash_plus_afs_to_deposits_pct"],
                           m["cre_to_tier1_plus_reserves_pct"], m["cet1_pct"],
                           m["deposit_growth_yoy_pct"]])
    bar_chart_svg(rows, out / "charts" / "run_risk_scores.svg")
    # SVB replay: $42bn day 1 (the actual 9 Mar 2023 outflow), then a
    # $60bn day 2 (part of the ~$100bn queued for 10 Mar), then $40bn.
    svb = records[(24735, PRIMARY_QUARTER)]
    bal = balance_from_record(svb)
    scen = replay(svb, [42_000_000, 60_000_000, 40_000_000],
                  borrowing_capacity=20_000_000)
    lines = ["# BankRun Radar - run report", "",
             f"Scoring date: Call Reports at {PRIMARY_QUARTER} (last quarter filed by "
             "SVB, Signature and First Republic before their 2023 failures).",
             f"Data: FDIC BankFind Suite API, cached in data/ (fetched: {fetched_on}).", "",
             "## Run-Risk Scores", "",
             "| Bank | Failed 2023 | Score | Band | Uninsured % | HTM-proxy/Eq | Cash+AFS/Dep % | CET1 % | Dep growth YoY % |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        m = r["metrics"]
        lines.append(f"| {r['bank']} | {'YES' if r['failed'] else '-'} | {r['score']} | {r['band']} | "
                     f"{m['uninsured_share_pct']} | {m['htm_proxy_to_equity_x']} | "
                     f"{m['cash_plus_afs_to_deposits_pct']} | {m['cet1_pct']} | {m['deposit_growth_yoy_pct']} |")
    failed_rows = [r for r in rows if r["failed"]]
    peer_rows = [r for r in rows if not r["failed"]]
    flagged = [r for r in failed_rows if r["score"] >= 55]
    lines += ["", "## Backtest verdict (honest)", "",
              f"- {len(flagged)} of {len(failed_rows)} failed banks scored HIGH or CRITICAL "
              f"on their last pre-failure Call Report: {', '.join(r['bank'] + ' (' + str(r['score']) + ')' for r in flagged) or 'none'}.",
              f"- Highest-scoring surviving peer: {max(peer_rows, key=lambda r: r['score'])['bank']} "
              f"({max(r['score'] for r in peer_rows)}). Peers are scored on the same date; several "
              "regionals that came under real pressure in March 2023 score ELEVATED/HIGH, which is "
              "the engine working as an early-warning (not a failure oracle).", "",
              "## SVB replay - deposit outflow waterfall", "",
              "Balance sheet (real, FDIC Dec-2022, $bn): "
              f"cash {bal['cash']/1e6:.1f}, AFS {bal['afs']/1e6:.1f}, HTM-proxy {bal['htm']/1e6:.1f}, "
              f"equity {bal['equity']/1e6:.1f}, deposits {bal['deposits']/1e6:.1f}.",
              "Scenario assumptions (labelled, not FDIC data): AFS sale discount 5%, HTM sale "
              "discount 17%, secured borrowing capacity $20bn.", "",
              "| Day | Outflow $bn | Cash used | AFS proceeds | Borrowing | HTM proceeds | Shortfall | Cum. losses | Equity after | Equity wiped |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for r in scen:
        lines.append(f"| {r['day']} | {r['outflow']/1e6:.0f} | {r['cash']/1e6:.1f} | {r['afs_proceeds']/1e6:.1f} | "
                     f"{r['borrowing']/1e6:.1f} | {r['htm_proceeds']/1e6:.1f} | {r['shortfall']/1e6:.1f} | "
                     f"{r['cum_losses']/1e6:.2f} | {r['equity_after']/1e6:.2f} | {'YES' if r['equity_wiped'] else 'no'} |")
    lines += ["", "See README.md for methodology, pricing pitch and limitations."]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    return rows, scen
