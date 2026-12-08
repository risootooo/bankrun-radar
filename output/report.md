# BankRun Radar - run report

Scoring date: Call Reports at 20221231 (last quarter filed by SVB, Signature and First Republic before their 2023 failures).
Data: FDIC BankFind Suite API, cached in data/ (fetched: 2026-12-08).

## Run-Risk Scores

| Bank | Failed 2023 | Score | Band | Uninsured % | HTM-proxy/Eq | Cash+AFS/Dep % | CET1 % | Dep growth YoY % |
|---|---|---|---|---|---|---|---|---|
| Silicon Valley Bank | YES | 72.1 | CRITICAL | 86.4 | 5.91 | 21.9 | 15.3 | -8.4 |
| First Republic Bank | YES | 66.8 | HIGH | 67.7 | 1.63 | 4.3 | 9.2 | 12.9 |
| Signature Bank | YES | 66.5 | HIGH | 89.7 | 0.97 | 27.6 | 10.4 | -16.5 |
| Zions Bank | - | 62.9 | HIGH | 49.8 | 2.35 | 19.3 | 9.7 | -13.0 |
| Wells Fargo Bank | - | 52.2 | ELEVATED | 50.8 | 1.84 | 18.4 | 11.9 | -6.8 |
| PNC Bank | - | 52.1 | ELEVATED | 43.5 | 2.19 | 17.7 | 10.2 | -4.7 |
| Huntington National Bank | - | 51.5 | ELEVATED | 55.9 | 1.01 | 19.7 | 10.0 | 3.7 |
| Western Alliance Bank | - | 51.1 | ELEVATED | 55.0 | 0.25 | 15.1 | 10.5 | 12.3 |
| Comerica Bank | - | 50.9 | ELEVATED | 62.0 | 0.01 | 34.6 | 9.9 | -12.5 |
| M&T Bank | - | 50.4 | ELEVATED | 47.2 | 0.56 | 22.4 | 11.2 | 24.1 |
| First Citizens Bank & Trust | - | 50.0 | ELEVATED | 32.2 | 1.03 | 16.2 | 11.4 | 73.6 |
| Citizens Bank (RI) | - | 48.9 | ELEVATED | 49.0 | 0.42 | 19.1 | 11.2 | 16.5 |
| Pacific Western Bank (PacWest) | - | 47.2 | ELEVATED | 50.2 | 0.57 | 20.6 | 10.3 | -2.5 |
| KeyBank | - | 47.0 | ELEVATED | 51.9 | 0.67 | 29.1 | 10.5 | -5.9 |
| Flagstar Bank (ex-NYCB) | - | 46.5 | ELEVATED | 33.3 | 0.0 | 17.5 | 11.0 | 214.9 |
| Bank of America | - | 45.7 | ELEVATED | 40.4 | 2.81 | 19.8 | 13.1 | -4.8 |
| Truist Bank | - | 42.6 | ELEVATED | 43.4 | 0.98 | 21.8 | 10.6 | -0.8 |
| Regions Bank | - | 37.7 | LOW | 37.1 | 0.08 | 29.9 | 10.8 | -5.2 |
| JPMorgan Chase Bank | - | 36.7 | LOW | 44.2 | 1.4 | 31.7 | 16.9 | -4.3 |
| Fifth Third Bank | - | 36.7 | LOW | 52.1 | 0.0 | 36.7 | 11.3 | -3.8 |
| Citibank | - | 33.8 | LOW | 45.4 | 1.6 | 39.5 | 14.8 | 4.8 |
| TD Bank | - | 26.2 | LOW | 33.2 | 0.0 | 58.8 | 17.8 | -11.1 |

## Backtest verdict (honest)

- 3 of 3 failed banks scored HIGH or CRITICAL on their last pre-failure Call Report: Silicon Valley Bank (72.1), First Republic Bank (66.8), Signature Bank (66.5).
- Highest-scoring surviving peer: Zions Bank (62.9). Peers are scored on the same date; several regionals that came under real pressure in March 2023 score ELEVATED/HIGH, which is the engine working as an early-warning (not a failure oracle).

## SVB replay - deposit outflow waterfall

Balance sheet (real, FDIC Dec-2022, $bn): cash 12.5, AFS 26.0, HTM-proxy 91.3, equity 15.5, deposits 175.4.
Scenario assumptions (labelled, not FDIC data): AFS sale discount 5%, HTM sale discount 17%, secured borrowing capacity $20bn.

| Day | Outflow $bn | Cash used | AFS proceeds | Borrowing | HTM proceeds | Shortfall | Cum. losses | Equity after | Equity wiped |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 42 | 12.5 | 24.7 | 4.8 | 0.0 | 0.0 | 1.30 | 14.16 | no |
| 2 | 60 | 0.0 | 0.0 | 15.2 | 44.8 | 0.0 | 10.48 | 4.98 | no |
| 3 | 40 | 0.0 | 0.0 | 0.0 | 31.0 | 9.0 | 16.82 | -1.37 | YES |

See README.md for methodology, pricing pitch and limitations.
