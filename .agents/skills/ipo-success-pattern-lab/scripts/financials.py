"""Offline helpers for comparable full-year statements and strict direct-peer selection."""
from datetime import date, datetime
import math
from statistics import median
import argparse
import json
from pathlib import Path

FINANCIAL={"bank","nbfc","mfi","hfc","life-insurer","general-insurer","financial-other"}
IDENTITY=("industry","model","segment","stage","scope","accounting","lease_policy","period_kind","unit","basis")
MISSING={"","na","n/a","missing","unknown","unavailable","other","mixed","none","unclassified"}


def val(x):
    if isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x):
        raise ValueError("need finite numeric input")
    return x


def ratio(a,b):
    return val(a)/val(b) if val(b)>0 else None


def metrics(row):
    if row.get("reconciled") is not True or row.get("scope") not in ("consolidated","standalone"):
        raise ValueError("reconcile scope and statements first")
    if row.get("period_kind")!="FY" or row.get("unit")!="INR_cr":
        raise ValueError("need comparable full FY, INR_cr")
    yrs=row["years"]
    if len(yrs)!=3 or any(b["fy"]!=a["fy"]+1 for a,b in zip(yrs,yrs[1:])):
        raise ValueError("need three consecutive complete fiscal years oldest first")
    if row.get("industry") in FINANCIAL or row.get("family")=="financial":
        return {"status":"use sector module","ratios":{},"unavailable":{"generic":"financial institution"}}
    if row.get("family")!="operating" or str(row.get("industry")).lower() in MISSING:
        raise ValueError("map the business before computing ratios")
    out,missing={},{}
    def put(name,fn):
        try:
            q=fn()
            if q is None:
                missing[name]="nonpositive denominator, invalid CAGR base or sign change"
            else:
                out[name]=val(q)
        except (KeyError,ValueError,ArithmeticError) as e:
            missing[name]=str(e)
    def total(k):
        return sum(val(r[k]) for r in yrs)
    y=yrs[-1]
    def last(k):
        return val(y[k])
    def avg(k):
        return (last(k)+val(yrs[-2][k]))/2
    def fcf():
        if last("cash_capex")<0:
            raise ValueError("cash capex must be a positive outflow magnitude")
        return last("cfo")-last("cash_capex")
    for k in ("revenue","pat","ebitda","eps"):
        put(k+"_cagr",lambda: (last(k)/val(yrs[0][k]))**0.5-1 if all(val(r[k])>0 for r in yrs) else None)
        put(k+"_yoy",lambda:ratio(last(k)-val(yrs[-2][k]),val(yrs[-2][k])))
    for k in ("ebitda","pat","ebit","cfo"):
        put(k+"_margin",lambda:ratio(last(k),last("revenue")))
    for k in ("pat","ebitda"):
        put("cfo_"+k+"_3y",lambda:ratio(total("cfo"),total(k)))
    put("fcf_cr",fcf)
    put("fcf_margin",lambda:ratio(fcf(),last("revenue")))
    put("roe",lambda:ratio(last("pat"),avg("equity")))
    put("roa",lambda:ratio(last("pat"),avg("assets")))
    put("roce",lambda:ratio(last("ebit"),avg("equity")+avg("debt")-avg("cash")))
    put("debt_equity",lambda:ratio(last("debt"),last("equity")))
    put("net_debt_ebitda",lambda:ratio(last("debt")-last("cash"),last("ebitda")))
    put("interest_cover",lambda:ratio(last("ebit"),last("finance_cost")))
    put("current_ratio",lambda:ratio(last("current_assets"),last("current_liabilities")))
    put("accruals",lambda:ratio(last("pat")-last("cfo"),avg("assets")))
    for name,item,flow in (("dso","receivables","revenue"),("dio","inventory","cogs"),("dpo","payables","purchases")):
        put(name,lambda:ratio(365*avg(item),last(flow)))
    put("ccc_days",lambda:out["dso"]+out["dio"]-out["dpo"])
    return {"status":"computed" if not missing else "partial","ratios":out,"unavailable":missing}


def ts(s):
    t=datetime.fromisoformat(s)
    if t.utcoffset() is None:
        raise ValueError("timezone missing")
    return t


def peers(subject,candidates,metric,cutoff):
    """Conservative peer median. A candidate is a dated row for a single metric."""
    at=ts(cutoff)
    for k in (*IDENTITY,"id","group"):
        if not isinstance(subject.get(k),str) or subject[k].strip().lower() in MISSING:
            raise ValueError("unresolved "+k)
    if subject["period_kind"]!="FY" or subject["unit"]!="INR_cr":
        raise ValueError("only consistent FY comparisons here")
    if ts(subject["available_at"])>at or date.fromisoformat(subject["period_end"])>at.date():
        raise ValueError("subject after cutoff")
    if subject.get("family")!="operating" or subject["industry"] in FINANCIAL:
        raise ValueError("sector-specific financial peer review required")
    seen={subject["id"]}
    accepted,rejected={},{}
    for p in candidates:
        ident=p["id"]
        if ident in seen or not isinstance(ident,str) or not ident.strip():
            raise ValueError("duplicate or self peer")
        seen.add(ident)
        reasons=[k for k in IDENTITY if p.get(k)!=subject[k]]
        if p.get("family")!="operating" or p.get("direct") is not True:
            reasons.append("not direct")
        if str(p.get("group")).strip().lower() in MISSING or p.get("group")==subject["group"]:
            reasons.append("related or unknown group")
        try:
            if ts(p["available_at"])>at or date.fromisoformat(p["period_end"])>at.date():
                reasons.append("after cutoff")
            if abs((date.fromisoformat(p["period_end"])-date.fromisoformat(subject["period_end"])).days)>92:
                reasons.append("period mismatch")
            if not p["source"] or not 1/3<=val(p["scale"])/val(subject["scale"])<=3 or p["scale"]<=0:
                reasons.append("scale or source")
            value=val(p["ratios"][metric])
        except (KeyError,ValueError,TypeError,ZeroDivisionError):
            reasons.append("missing or invalid basis")
        if reasons:
            rejected[ident]=reasons
        else:
            accepted[ident]=value
    return {"metric":metric,"n":len(accepted),"accepted":accepted,"rejected":rejected,
            "median":median(accepted.values()) if len(accepted)>=3 else None,
            "status":"direct median" if len(accepted)>=3 else "insufficient peers"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["metrics","peers"])
    p.add_argument("input",type=Path)
    a=p.parse_args()
    x=json.loads(a.input.read_text(encoding="utf-8-sig"))
    print(json.dumps(metrics(x) if a.action=="metrics" else peers(**x),indent=2,allow_nan=False))
