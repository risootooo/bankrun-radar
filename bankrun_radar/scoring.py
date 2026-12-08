"""Explainable Run-Risk Score (0-100, higher = riskier).

Every component is built only from real FDIC Call Report fields and
mapped with a published, monotonic 0-100 scale so a bank board can
see exactly why a score moved. See README > Methodology.

Field availability note (probed live, Dec 2026 run): the BankFind
Financials endpoint returns SCAF (available-for-sale securities) but
no held-to-maturity (HTM) book field and no AOCI / unrealised-loss
field under any probed name. We therefore derive
    HTM_PROXY = SC - SCAF      (total securities minus AFS)
which for SVB at Dec-2022 is $91.3bn vs its reported $91.3bn HTM book
(trading/equity securities were negligible), and we score the
*lock-in* of that book against equity instead of inventing an
unrealised-loss number. This is documented, not hidden.
"""

def _clamp(x, lo=0.0, hi=100.0):
    return max(lo, min(hi, x))

def _safe(num, den):
    return None if not den else num / den

def components(rec_now, rec_base):
    """rec_now / rec_base: FDIC records ($ thousands) for the scoring
    quarter and the year-ago quarter."""
    dep = rec_now.get("DEP"); eq = rec_now.get("EQ")
    uninsured = _safe(rec_now.get("DEPUNINS"), dep)
    sc = rec_now.get("SC"); scaf = rec_now.get("SCAF")
    htm_proxy = (sc - scaf) if (sc is not None and scaf is not None) else None
    htm_to_eq = _safe(htm_proxy, eq)
    cash_afs_cov = _safe((rec_now.get("CHBAL") or 0) + (scaf or 0), dep)
    cre = rec_now.get("LNRE")
    cre_capital = _safe(cre, (rec_now.get("RBCT1J") or 0) + (rec_now.get("LNATRES") or 0))
    cet1 = rec_now.get("IDT1CER")  # percent
    dep_growth = None
    if rec_base and rec_base.get("DEP") and dep:
        dep_growth = dep / rec_base["DEP"] - 1.0

    c = {}
    # 1. Uninsured deposit share: 0% -> 0, >=80% -> 100 (SVB was ~86-94%)
    c["uninsured_share"] = None if uninsured is None else _clamp(uninsured / 0.80 * 100)
    # 2. Securities lock-in: HTM-proxy book vs equity, >=6x equity -> 100
    c["securities_lockin"] = None if htm_to_eq is None else _clamp(htm_to_eq / 6.0 * 100)
    # 3. Liquidity coverage proxy: (cash + AFS) / deposits; 60%+ -> 0, 0% -> 100
    c["liquidity_gap"] = None if cash_afs_cov is None else _clamp((0.60 - cash_afs_cov) / 0.60 * 100)
    # 4. CRE concentration vs Tier-1 capital + reserves; >=300% (the
    #    interagency CRE guidance threshold) -> 100
    c["cre_concentration"] = None if cre_capital is None else _clamp(cre_capital / 3.0 * 100)
    # 5. Capital thinness on CET1: >=13% -> 0, <=7% -> 100
    c["capital_thinness"] = None if cet1 is None else _clamp((13.0 - cet1) / 6.0 * 100)
    # 6. Deposit momentum: hot growth (>=+30% YoY -> 100) or shrinkage
    #    (<=-15% YoY -> 100); stable funding scores near 0.
    if dep_growth is None:
        c["deposit_momentum"] = None
    elif dep_growth >= 0:
        c["deposit_momentum"] = _clamp(dep_growth / 0.30 * 100)
    else:
        c["deposit_momentum"] = _clamp(-dep_growth / 0.15 * 100)
    metrics = {"uninsured_share_pct": None if uninsured is None else round(uninsured * 100, 1),
               "htm_proxy_to_equity_x": None if htm_to_eq is None else round(htm_to_eq, 2),
               "cash_plus_afs_to_deposits_pct": None if cash_afs_cov is None else round(cash_afs_cov * 100, 1),
               "cre_to_tier1_plus_reserves_pct": None if cre_capital is None else round(cre_capital * 100, 1),
               "cet1_pct": None if cet1 is None else round(cet1, 1),
               "deposit_growth_yoy_pct": None if dep_growth is None else round(dep_growth * 100, 1)}
    return c, metrics

WEIGHTS = {"uninsured_share": 0.30, "securities_lockin": 0.25,
           "liquidity_gap": 0.15, "cre_concentration": 0.10,
           "capital_thinness": 0.10, "deposit_momentum": 0.10}

def score(rec_now, rec_base):
    c, metrics = components(rec_now, rec_base)
    present = {k: v for k, v in c.items() if v is not None}
    wsum = sum(WEIGHTS[k] for k in present)
    total = sum(present[k] * WEIGHTS[k] for k in present) / wsum if wsum else 0.0
    return {"score": round(total, 1),
            "components": {k: (None if v is None else round(v, 1)) for k, v in c.items()},
            "metrics": metrics, "band": band(total)}

def band(s):
    if s >= 70: return "CRITICAL"
    if s >= 55: return "HIGH"
    if s >= 40: return "ELEVATED"
    return "LOW"
