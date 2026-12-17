"""Fail-closed review of externally computed holdout diagnostics. Never emits a score."""
import argparse
from datetime import date
import json
import math
from pathlib import Path

from outcomes import iso, require

COMPONENTS = ("open20", "hold20", "joint20", "open30", "hold30", "joint30")


def finite(n):
    return type(n) in (int, float) and math.isfinite(n)


def review(data):
    """Apply necessary conditions only. An independent release review is still required."""
    as_of = date.fromisoformat(iso(data["as_of"]))
    trained = date.fromisoformat(iso(data["training_end"]))
    require(0 <= (as_of-trained).days <= 180, "stale or future model")
    require(data["stage"] in ("prebook","final") and
            (data["board"], data["platform"]) in (("Mainboard","MAIN"),("SME","NSE"),("SME","BSE")),
            "unsupported domain")
    flags = ("provenance_verified","integrity_verified","precision_justified","baselines_passed",
             "subgroups_covered","direction_stable","time_purge_verified","nesting_verified")
    failures = [name for name in flags if data.get(name) is not True]
    require(data["provenance"] in ("official-exchange-listing-history","user-supplied-verified",
                                   "licensed-market-data"), "unsupported source")
    components = data["components"]
    for name in COMPONENTS:
        row = components.get(name,{})
        if not all(type(row.get(k)) is int and row[k] >= 20 for k in ("positive","negative")):
            failures.append(name+": insufficient holdout counts")
        keys = ("skill_lower95","brier_skill","slope","slope_lower95","slope_upper95","intercept")
        if not all(finite(row.get(k)) for k in keys):
            failures.append(name+": missing diagnostics")
            continue
        if not 0 < row["skill_lower95"] <= row["brier_skill"] <= 1:
            failures.append(name+": Brier skill")
        if not (0.7 <= row["slope"] <= 1.3 and abs(row["intercept"]) <= 0.25
                and row["slope_lower95"] <= row["slope"] <= row["slope_upper95"]
                and 0 < row["slope_upper95"]-row["slope_lower95"] <= 1):
            failures.append(name+": calibration")
    if not failures:
        for t in ("20","30"):
            a,b,j = [components[k+t] for k in ("open","hold","joint")]
            if (a["positive"] != b["positive"]+b["negative"] or j["positive"] != b["positive"]
                    or j["negative"] != a["negative"]+b["negative"]):
                failures.append(t+": inconsistent populations")
        for key in ("open","joint"):
            lo,hi = components[key+"20"],components[key+"30"]
            if (lo["positive"] < hi["positive"] or
                    lo["positive"]+lo["negative"] != hi["positive"]+hi["negative"]):
                failures.append(key+": inconsistent thresholds")
    return dict(status="withhold" if failures else "independent review required",
                probability_basis="none", failures=failures)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input",type=Path)
    print(json.dumps(review(json.loads(cli.parse_args().input.read_text(encoding="utf-8"))),indent=2))
