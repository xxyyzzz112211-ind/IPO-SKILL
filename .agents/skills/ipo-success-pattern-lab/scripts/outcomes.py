"""Compute nested 20/30 IPO outcomes from normalized, dated venue observations. Offline."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from fractions import Fraction as F
import json
import math
from pathlib import Path
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def iso(s):
    require(isinstance(s,str) and date.fromisoformat(s).isoformat() == s, "invalid ISO date")
    return s


def num(s):
    require(isinstance(s,(str,int,Decimal)) and not isinstance(s,bool), "use decimal strings or integers")
    require(re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,12})?", str(s)), "invalid price or factor")
    x = F(str(s))
    require(x > 0, "zero/nonpositive price or factor")
    return x


def pct(r):
    return round(float((r-1)*100), 6)


def classify(o, closes, issue, t):
    cut = issue * F(100+t,100)
    return ("F3" if o < issue else "F2" if o < cut else
            "F1" if min(closes) < cut else "S")


def result(x, window=25):
    require(window in (25,26,40), "invalid diagnostic horizon")
    out = {k:x.get(k) for k in ("id","board","venue","listing","as_of","source","issue_source",
                                 "calendar_source","provenance","issue_price")}
    if isinstance(out["issue_price"],Decimal):
        out["issue_price"] = str(out["issue_price"])
    out.update(label20="NC",label30="NC",group="NC",reason=None)
    try:
        require(x["board"] in ("Mainboard","SME") and x["venue"] in ("NSE","BSE"), "invalid board or venue")
        require(all(isinstance(x[k],str) and x[k].strip() for k in
                    ("id","source","issue_source","calendar_source","provenance")), "missing evidence")
        require(x["provenance"] in ("official-exchange-listing-history","licensed-market-data",
                                    "user-supplied-verified","synthetic-test-fixture"),"unsupported provenance")
        issue = num(x["issue_price"])
        start, end = iso(x["listing"]), iso(x["as_of"])
        dates = [iso(s) for s in x["sessions"]]
        require(x.get("calendar_verified") is True and dates == sorted(set(dates))
                and dates and dates[0]==start and dates[-1]<=end, "unverified, duplicate or out-of-order calendar")
        if len(dates)<window:
            out.update(label20="PENDING",label30="PENDING",group="PENDING",reason=f"under {window} completed sessions")
            return out
        require(x.get("actions_verified") is True, "unresolved corporate actions")
        require(x.get("open_verified") is True, "unresolved listing open")
        rows = x["rows"]
        bydate = {iso(r["date"]):r for r in rows}
        require(len(rows)==len(bydate) and set(bydate)<=set(dates), "duplicate or off-calendar observation")
        closes, lows, highs, opens, switches, idle, series = [], [], [], [], [], [], []
        previous_factor = F(1)
        for i,d in enumerate(dates[:window],1):
            require(d in bydate, "missing session "+d)
            r = bydate[d]
            require(r.get("status") in ("trade","no_trade"), "unresolved trading status "+d)
            for key in ("id", "venue", "isin"):
                if key in r:
                    require(key in x and r[key] == x[key], "identity mismatch "+d)
            require(r.get("currency", x.get("currency", "INR")) == "INR", "currency mismatch "+d)
            factor = num(r["factor_num"])/num(r["factor_den"])
            if factor != previous_factor:
                require(i>1 and str(r.get("action_ref") or "").strip(), "unverified factor change "+d)
            if r.get("prev_close") is not None:
                expected = closes[-1] if closes else issue
                require(num(r["prev_close"])*factor == expected or
                        str(r.get("continuity_ref") or "").strip(), "reconcile previous close "+d)
            if r["status"]=="no_trade":
                require(i>1 and str(r.get("no_trade_ref") or "").strip(), "unverified no-trade "+d)
                idle.append(i)
                op = hi = lo = cl = closes[-1]
            else:
                if "volume" in r and r["volume"] is not None:
                    num(r["volume"])
                op,hi,lo,cl = [num(r[k])*factor for k in ("open","high","low","close")]
                require(lo<=min(op,cl) and hi>=max(op,cl), "invalid OHLC "+d)
            if series and r.get("series")!=series[-1]:
                switches.append(i)
            series.append(r.get("series"))
            closes.append(cl)
            opens.append(op)
            highs.append(hi)
            lows.append(lo)
            previous_factor=factor
        o=opens[0]
        if window!=25:
            require(not idle,"no-trade in extended window")
            if window==26:
                return {f"after_listing_rule{t}":classify(o,closes[1:26],issue,t)=="S" for t in (20,30)}
            return {"session40":dates[39],"close40_pct":pct(closes[39]/issue),
                    "return_from_open40_pct":pct(closes[39]/o)}
        out.update(session25=dates[24],no_trade_sessions=idle,series_changes=switches,open_pct=pct(o/issue))
        if idle:
            if len(idle)<=3:
                for t in (20,30):
                    out[f"carry_label{t}"]=classify(o,closes,issue,t)
            out["reason"]="confirmed no-trade in primary window"
            return out
        peak, dd = o, F(0)
        for cl in closes:
            peak=max(peak,cl)
            dd=min(dd,cl/peak-1)
        out.update(min_close_date=dates[closes.index(min(closes))],
                   min_low_date=dates[lows.index(min(lows))],
                   listing_volume=str(bydate[start]["volume"]) if bydate[start].get("volume") is not None else None,
                   close1_pct=pct(closes[0]/issue),high1_pct=pct(highs[0]/issue),
                   low1_pct=pct(lows[0]/issue),min_close_pct=pct(min(closes)/issue),
                   min_low_pct=pct(min(lows)/issue),min_close_day=closes.index(min(closes))+1,
                   close25_pct=pct(closes[-1]/issue),peak_close_pct=pct(max(closes)/issue),
                   open_to_worst_close_pct=pct(min(closes)/o),open_to_worst_low_pct=pct(min(lows)/o),
                   max_drawdown_pct=round(float(dd*100),6),return_from_open25_pct=pct(closes[-1]/o),
                   held_actual_open=min(closes)>=o)
        for t in (20,30):
            cut = issue*F(100+t,100)
            below=[i for i,c in enumerate(closes,1) if c<cut]
            lab=classify(o,closes,issue,t)
            out.update({f"label{t}":lab,f"pop{t}":o>=cut,f"breaches{t}":len(below),
                        f"first_breach{t}":below[0] if below else None,
                        f"first_breach_date{t}":dates[below[0]-1] if below else None,
                        f"survived{t}":{str(day):not below or below[0]>day for day in (1,5,10,15,20,25)}
                                      if o>=cut else None,
                        f"low_rule{t}":o>=cut and min(lows)>=cut,
                        f"close_rule{t}":not below,f"relaxed_rule{t}":o>=cut and len(below)<=2,
                        f"endpoint_rule{t}":o>=cut and closes[-1]>=cut,
                        f"full_open_rule{t}":o>=cut and min(closes)>=o})
        for h in (26,40):
            if len(dates)<h:
                out[f"extension{h}"]="PENDING"
            else:
                extra=result(x,h)
                if "reason" in extra:
                    out[f"extension{h}"]="NC: "+extra["reason"]
                else:
                    out.update(extra)
                    out[f"extension{h}"]="OK"
        out["only20_open_band"]=("30_or_more" if o>=issue*F(13,10) else "20_to_under_30") if (
            out["label20"]=="S" and out["label30"]!="S") else None
        require(out["label30"]!="S" or out["label20"]=="S","nesting error")
        out["group"]="BOTH" if out["label30"]=="S" else "ONLY20" if out["label20"]=="S" else "NEITHER"
    except (KeyError,TypeError,ValueError,ArithmeticError) as e:
        out.update(label20="NC",label30="NC",group="NC",reason=str(e))
    return out


def wilson(k,n):
    if not n:
        return {"k":k,"n":0,"rate":None,"ci95":None}
    z=1.95996398454
    p=k/n
    den=1+z*z/n
    m=(p+z*z/(2*n))/den
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return {"k":k,"n":n,"rate":p,"ci95":[max(0,m-h),min(1,m+h)]}


def summary(records):
    groups=defaultdict(list)
    for r in records:
        for venue in [r["venue"],"ALL"]:
            groups[(r["board"],venue,r["provenance"])].append(r)
    output=[]
    for (board,venue,provenance),g in groups.items():
        for t in (20,30):
            c=Counter(r[f"label{t}"] for r in g)
            n=sum(c[v] for v in ("S","F1","F2","F3"))
            pops=c["S"]+c["F1"]
            denom=n+c["NC"]
            output.append(dict(board=board,venue=venue,provenance=provenance,threshold_pct=t,
                classes=dict(c),groups=dict(Counter(r["group"] for r in g)),
                sustain=wilson(c["S"],n),pop=wilson(pops,n),conditional=wilson(c["S"],pops),
                below_issue=wilson(c["F3"],n),
                missing_bounds=([c["S"]/denom,(c["S"]+c["NC"])/denom] if denom else None)))
    return output


def batch(data):
    require(isinstance(data,list) and data, "expected non-empty JSON array")
    ids=[x["id"] for x in data]
    require(all(isinstance(k,str) and k.strip() for k in ids) and len(ids)==len(set(ids)),
            "missing or duplicate offer ID")
    require(all(x.get("board") in ("Mainboard","SME") and x.get("venue") in ("NSE","BSE") for x in data),
            "invalid batch identity or venue")
    require(len({x["as_of"] for x in data})==1, "mixed as-of dates")
    require(len({x.get("provenance")=="synthetic-test-fixture" for x in data})==1, "mixed synthetic and real")
    records=[result(x) for x in data]
    return {"outcomes":records,"rates_by_provenance":summary(records)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    ans=batch(json.loads(a.input.read_text(encoding="utf-8-sig"),parse_float=Decimal))
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(ans,f,ensure_ascii=False,indent=2,allow_nan=False)
