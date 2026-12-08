"""Deposit-outflow liquidity waterfall (the 'SVB replay').

Given a bank's real Call Report balance sheet, meet a deposit outflow
in the order a treasurer actually would:
  1. cash & balances due from banks (CHBAL)        - no loss
  2. sell AFS securities (SCAF)                    - scenario discount
  3. secured borrowing capacity (FHLB-style)       - no loss, capped
  4. sell HTM-proxy book (SC - SCAF)               - scenario discount,
     crystallising the loss that accounting had kept out of equity
Equity is wiped when cumulative crystallised losses >= reported equity.
Discounts and borrowing capacity are SCENARIO ASSUMPTIONS (labelled,
configurable) - the balance-sheet inputs are real FDIC data.
"""

def waterfall(balance, outflow, afs_discount=0.05, htm_discount=0.17,
              borrowing_capacity=0.0):
    cash = balance["cash"]; afs = balance["afs"]; htm = balance["htm"]
    equity = balance["equity"]
    remaining = float(outflow); used = {"cash": 0.0, "afs_proceeds": 0.0,
        "borrowing": 0.0, "htm_proceeds": 0.0}
    losses = 0.0
    take = min(cash, remaining); used["cash"] = take; remaining -= take
    if remaining > 0 and afs > 0:
        book_needed = remaining / (1 - afs_discount)
        book_sold = min(afs, book_needed)
        proceeds = book_sold * (1 - afs_discount)
        used["afs_proceeds"] = proceeds; losses += book_sold - proceeds
        remaining -= proceeds
    if remaining > 0:
        take = min(borrowing_capacity, remaining)
        used["borrowing"] = take; remaining -= take
    if remaining > 0 and htm > 0:
        book_needed = remaining / (1 - htm_discount)
        book_sold = min(htm, book_needed)
        proceeds = book_sold * (1 - htm_discount)
        used["htm_proceeds"] = proceeds; losses += book_sold - proceeds
        remaining -= proceeds
    return {"outflow": outflow, **used, "shortfall": max(remaining, 0.0),
            "losses_crystallised": losses,
            "equity_after": equity - losses,
            "equity_wiped": losses >= equity,
            "met": remaining <= 1e-6}

def balance_from_record(rec):
    sc, scaf = rec.get("SC") or 0, rec.get("SCAF") or 0
    return {"cash": rec.get("CHBAL") or 0, "afs": scaf,
            "htm": max(sc - scaf, 0), "equity": rec.get("EQ") or 0,
            "deposits": rec.get("DEP") or 0}

def replay(rec, daily_outflows, **kw):
    """Run sequential outflow days against one balance sheet snapshot
    (static-balance-sheet stress convention; losses reduce equity)."""
    bal = balance_from_record(rec); rows = []
    cum_loss = 0.0
    for i, out in enumerate(daily_outflows, 1):
        r = waterfall({**bal, "equity": bal["equity"] - cum_loss}, out, **kw)
        cum_loss += r["losses_crystallised"]
        r["day"] = i; r["cum_losses"] = cum_loss
        r["equity_after"] = bal["equity"] - cum_loss
        r["equity_wiped"] = cum_loss >= bal["equity"]
        rows.append(r)
        # deplete the balance sheet for the next day
        bal["cash"] -= r["cash"]; bal["afs"] -= (r["afs_proceeds"] / (1 - kw.get("afs_discount", 0.05)) if r["afs_proceeds"] else 0)
        bal["htm"] -= (r["htm_proceeds"] / (1 - kw.get("htm_discount", 0.17)) if r["htm_proceeds"] else 0)
        kw["borrowing_capacity"] = max(kw.get("borrowing_capacity", 0.0) - r["borrowing"], 0.0)
    return rows
