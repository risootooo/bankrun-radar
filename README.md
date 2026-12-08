# BankRun Radar

**A bank-run early-warning engine built on real FDIC Call Report data — the tool that would have flagged Silicon Valley Bank, Signature and First Republic on public data, months before they failed.**

![Run-Risk Scores](output/charts/run_risk_scores.svg)

## The pitch

**Customer:** the ~4,000 US community and regional banks, their boards and ALCO committees, deposit brokers, and the fintechs that bank with them.

**Pain:** In March 2023, Silicon Valley Bank lost **$42bn of deposits in a single day** and failed within 48 hours. Signature and First Republic followed. Every input that killed them — an 86–94% uninsured deposit base, a held-to-maturity securities book nearly 6× equity, cash + sellable securities covering barely a fifth of deposits — was sitting in **public FDIC Call Reports filed weeks earlier**. Nobody had productised watching it. Existing treasury/risk tools look inward at a bank's own books; nobody sells a bank a quarterly, peer-benchmarked *run-risk* score with a "how many days of outflow can we survive?" simulator attached.

**Product:** BankRun Radar scores every bank in a peer set each quarter on an explainable 0–100 Run-Risk Score, decomposes it into the six drivers a board actually asks about, and replays an SVB-style outflow against the bank's own balance sheet — cash first, then AFS sales, then secured borrowing, then the HTM sale that crystallises the fatal loss — showing the exact day equity is wiped.

**Pricing (proposed):** $499/mo per bank for the quarterly radar + board pack; $1,499/mo with the outflow simulator and peer benchmarking; enterprise tier for deposit brokers and banking-as-a-service platforms monitoring every partner bank. One prevented deposit-franchise scare pays for a decade of subscription.

## Honest results — actual run on real FDIC data

Scored on **31 Dec 2022 Call Reports** — the last quarter SVB, Signature and First Republic filed before failing — against 19 surviving peers (data fetched 2026-12-08 from the FDIC BankFind Suite API and cached in [`data/`](data/)):

| Bank | Failed 2023 | Run-Risk Score | Band | Uninsured deposits | HTM-proxy / equity |
|---|---|---|---|---|---|
| Silicon Valley Bank | **YES** | **72.1** | CRITICAL | 86.4% | 5.91× |
| First Republic Bank | **YES** | **66.8** | HIGH | 67.7% | 1.63× |
| Signature Bank | **YES** | **66.5** | HIGH | 89.7% | 0.97× |
| Zions Bank | – | 62.9 | HIGH | 49.8% | 2.35× |
| Wells Fargo Bank | – | 52.2 | ELEVATED | 50.8% | 1.84× |
| Western Alliance Bank | – | 51.1 | ELEVATED | 55.0% | 0.25× |
| JPMorgan Chase Bank | – | 36.7 | LOW | 44.2% | 1.40× |
| TD Bank | – | 26.2 | LOW | 33.2% | 0.00× |

**Backtest verdict:** all three failed banks are the **top three scores in the entire set**, flagged HIGH/CRITICAL on public data filed before they failed. The engine is an early-warning, not an oracle: Zions (62.9, HIGH) survived — it genuinely did come under pressure in March 2023 — and several regionals score ELEVATED. Full table: [`output/scores.csv`](output/scores.csv) and [`output/report.md`](output/report.md).

**SVB replay:** against SVB's real Dec-2022 balance sheet (cash $12.5bn, AFS $26.0bn, HTM-proxy $91.3bn, equity $15.5bn), a $42bn day-1 outflow (what actually happened on 9 Mar 2023) is met from cash + AFS sales + $4.8bn borrowing; a $60bn day 2 forces HTM sales crystallising $9.2bn of losses; on day 3 the remaining HTM book is exhausted, the outflow cannot be fully met, and **cumulative crystallised losses ($16.8bn) exceed reported equity ($15.5bn) — equity wiped**. Scenario discounts (AFS 5%, HTM 17%) and the $20bn borrowing capacity are labelled assumptions in the code, not FDIC data.

## Quick start

```bash
python -m bankrun_radar            # score from cached FDIC data -> output/
python -m bankrun_radar --fetch    # refresh data/ from the FDIC API first
pytest -q                          # 17 tests
```

No dependencies (Python 3.10+ standard library only), no API keys. Outputs: `output/report.md`, `output/scores.csv`, `output/charts/run_risk_scores.svg`.

## Methodology

Composite Run-Risk Score (0–100, higher = riskier), each component a published monotonic mapping of one real Call Report ratio:

| Component | Weight | Input (FDIC fields) | Scale |
|---|---|---|---|
| Uninsured deposit share | 30% | `DEPUNINS / DEP` | 0% → 0, ≥80% → 100 |
| Securities lock-in | 25% | `(SC − SCAF) / EQ` (HTM-proxy vs equity) | ≥6× → 100 |
| Liquidity gap | 15% | `(CHBAL + SCAF) / DEP` | ≥60% cover → 0, 0% → 100 |
| Real-estate loan concentration | 10% | `LNRE / (RBCT1J + LNATRES)` | ≥300% → 100 (interagency CRE guidance threshold) |
| Capital thinness | 10% | CET1 ratio `IDT1CER` | ≥13% → 0, ≤7% → 100 |
| Deposit momentum | 10% | YoY deposit growth `DEP` vs year-ago quarter | ≥+30% or ≤−15% → 100 |

Bands: ≥70 CRITICAL · ≥55 HIGH · ≥40 ELEVATED · else LOW. Missing components are re-weighted, never silently zeroed.

The outflow simulator (`bankrun_radar/simulate.py`) meets outflows in treasurer order — cash → AFS sales → secured borrowing capacity → HTM-proxy sales — and tracks crystallised losses against equity. A unit test enforces cash conservation: proceeds + shortfall always equal the outflow.

## Data notes — what the FDIC API does and does not give you

- Source: **FDIC BankFind Suite API**, `Financials` endpoint (Call Reports), `https://api.fdic.gov/banks` — free, no key. Every cached record in `data/` carries its exact source URL; `data/manifest.json` records fields and fetch date (2026-12-08). All amounts $ thousands as reported.
- 22 banks × 4 quarters (Dec-2021, Jun-2022, Sep-2022, Dec-2022) = **88 real records**, all found.
- **Documented field gaps (probed live):** the Financials endpoint returns `SCAF` (available-for-sale securities) but **no HTM book field and no AOCI / unrealised-loss field** under any probed name (`SCHTM`, `SCHT`, `AOCI`, `UGLAFS`, … all return nothing). Rather than invent unrealised losses, the engine derives **HTM-proxy = SC − SCAF** (total securities minus AFS). For SVB at Dec-2022 that is $91.3bn — matching its reported HTM book, since its trading/equity securities were negligible — and scores the *lock-in* of that book against equity. The sale discount in the simulator is an explicit scenario assumption.
- `LNRE` (real-estate loans) includes 1–4 family residential mortgages, so mortgage-heavy lenders (e.g. First Republic) score at the cap on that 10%-weight component. It is a concentration measure, not a pure CRE measure.
- `DEPUNINS` is the FDIC's own estimate of uninsured deposits from Call Report Schedule RC-O, not a bank-disclosed exact figure.

## Limitations

- Quarterly Call Reports lag reality by weeks; a run develops in hours. This is a *vulnerability* radar, not a run predictor — pair it with market/social signals for timing.
- Static balance sheet in the simulator: no management actions, no Fed facilities (the 2023 Bank Term Funding Program would have changed SVB's day-2 math), no deposit beta dynamics.
- One scoring date is backtested (Dec-2022). The weights are judgmental, published, and deliberately simple — they are a starting point for a paid calibration dataset, not a fitted model.
- First Republic's true fragility (low-yield loan book fair value) is only partially visible in Call Report fields; it still flagged HIGH, but via uninsured share and its 4.3% cash+AFS deposit coverage.

## Layout

```
bankrun_radar/   fdic.py (API + cache) · registry.py (banks/quarters)
                 scoring.py (explainable score) · simulate.py (waterfall)
                 report.py (report/CSV/SVG) · cli.py
data/            88 cached FDIC records + manifest.json (source URLs, fetch date)
tests/           17 pytest tests — score bounds, waterfall conservation,
                 flagging logic on the cached real data
output/          generated report.md, scores.csv, charts/
examples/ci.yml  example CI (docs only — see file)
```

Built by Samrat Banerjee ([github.com/risootooo](https://github.com/risootooo)) as a working prototype of a fundable bank-risk product. MIT licence.
