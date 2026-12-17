"""Compare verified, page-mapped numeric extracts and check accounting bridges."""
import argparse
from decimal import Decimal, localcontext
import json
from pathlib import Path
import re

from financials import ts
from outcomes import require

UNITS = {"INR": ("INR_cr", "0.0000001"), "INR_lakh": ("INR_cr", "0.01"),
         "INR_million": ("INR_cr", "0.1"), "INR_cr": ("INR_cr", "1"),
         "shares": ("shares", "1"), "INR_per_share": ("INR_per_share", "1")}
BRIDGES = {
    "assets": {"equity": 1, "liabilities": 1},
    "pat": {"pbt": 1, "tax": -1},
    "cfo": {"pbt": 1, "noncash_and_reclass": 1, "wc_cash_effect": 1, "tax_paid": -1},
    "closing_cash": {"opening_cash": 1, "cfo": 1, "cfi": 1, "cff": 1, "fx": 1},
    "post_shares": {"existing_shares": 1, "fresh_shares": 1},
    "net_fresh": {"fresh_proceeds": 1, "issuer_expenses": -1},
    "objects_total": {"net_fresh": 1},
}


def normalized(fact):
    raw = fact["raw"]
    require(isinstance(raw, str) and re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,9})?", raw),
            "use signed decimal strings at filed precision")
    require(fact["unit"] in UNITS, "unknown unit")
    unit, factor = UNITS[fact["unit"]]
    x = Decimal(raw)
    require(unit != "shares" or x == x.to_integral_value(), "fractional share count")
    step = Decimal(0) if unit == "shares" else Decimal(1).scaleb(x.as_tuple().exponent)
    return unit, x * Decimal(factor), step * Decimal(factor) / 2


def facts(doc, cutoff):
    require(ts(doc["published_at"]) <= ts(doc["available_at"]) <= cutoff, "future filing")
    require(doc["source_ref"].strip() and doc["doc_id"].strip() and doc["offer_id"].strip(),
            "missing source or identity")
    rows = {}
    for f in doc["facts"]:
        key = (f["field"], f["period"], f["scope"])
        require(all(s.strip() for s in key) and key not in rows, "ambiguous field")
        require(f["verified"] is True and f["page_ref"].strip(), "unreviewed fact")
        rows[key] = (*normalized(f), f["page_ref"])
    return rows


def compare(data):
    old, new = data["draft"], data["filing"]
    cutoff = ts(data["cutoff"])
    right = facts(new, cutoff)
    if old is None:
        left = {}
    else:
        require(old["offer_id"] == new["offer_id"] and old["doc_id"] != new["doc_id"]
                and ts(old["published_at"]) <= ts(new["published_at"]), "document mismatch")
        left = facts(old, cutoff)
    changes = []
    for field, period, scope in sorted(left.keys() | right.keys()):
        key = (field, period, scope)
        a, b = left.get(key), right.get(key)
        item = dict(field=field, period=period, scope=scope, unit=(a or b)[0],
                    before=a[1] if a else None, after=b[1] if b else None,
                    old_page=a[3] if a else None, new_page=b[3] if b else None,
                    change=None, relative=None)
        if a and b:
            require(a[0] == b[0], "incomparable units")
            diff = b[1] - a[1]
            item.update(status="comparable", change=diff, relative=diff/a[1] if a[1] > 0 else None)
        else:
            item["status"] = "draft_unavailable" if old is None else "new_key" if b else "absent_in_new"
        changes.append(item)
    checks = []
    for period, scope in sorted({k[1:] for k in right}):
        for total, terms in BRIDGES.items():
            equation = {total: -1, **terms}
            values = {k: right.get((k, period, scope)) for k in equation}
            missing = [k for k, v in values.items() if v is None]
            row = dict(period=period, scope=scope, bridge=total, missing=missing, status="unavailable")
            if not missing:
                unit = "shares" if total == "post_shares" else "INR_cr"
                require(all(v[0] == unit for v in values.values()), "bridge unit mismatch")
                residual = sum(values[k][1] * sign for k, sign in equation.items())
                tolerance = sum(v[2] for v in values.values())
                row.update(residual=residual, tolerance=tolerance,
                           status="pass" if abs(residual) <= tolerance else "quarantine")
            checks.append(row)
    return dict(offer_id=new["offer_id"], cutoff=data["cutoff"],
                documents=[{k: d[k] for k in ("doc_id","source_ref","published_at","available_at")}
                           for d in (old,new) if d], delta=changes, checks=checks)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    with localcontext() as ctx:
        ctx.prec = 42
        print(json.dumps(compare(json.loads(cli.parse_args().input.read_text(encoding="utf-8"))),
                         default=str, indent=2, allow_nan=False))
