"""Optional retail listing scenarios and decision rules. No live access or account actions."""
import argparse
import csv
import hashlib
import json
import math
from datetime import date, timedelta
from pathlib import Path
from mainboard import batch, count, label, loc, num, positive, require, stamp

STATES = ("bear", "fair", "bull")
RULES = {"standard": (5, 2, 1, 3), "strict": (10, 2, 1, 5)}
FIELDS = ("qib", "nii", "retail", "total")


def regime(ret):
    return "bear" if ret <= -.01 else "bull" if ret >= .01 else "fair"


def quantile(values, q):
    ordered = sorted(values)
    idx = (len(ordered) - 1) * q
    k = int(idx)
    return ordered[k] + (ordered[math.ceil(idx)] - ordered[k]) * (idx-k)


def features(values):
    v = {k:float(num(values[k])) for k in ("size", "primary", "market", "sector", "vix")}
    require(v["size"]>0 and 0<=v["primary"]<=1 and v["vix"]>0, "bad feature scale")
    require(abs(v["market"])<=1 and abs(v["sector"])<=1,"use decimal returns")
    v.update(family=label(values["family"]), profile=label(values["profile"]))
    return v


def distance(x, y):
    gaps = [
        (.30,abs(math.log10(x["size"]/y["size"]))),
        (.20,abs(x["primary"]-y["primary"])),
        (.15,x["profile"]!=y["profile"]),
        (.15,x["family"]!=y["family"]),
        (.10,abs((x["sector"]-x["market"])-(y["sector"]-y["market"]))/.1),
        (.10,abs(x["vix"]-y["vix"])/10),
    ]
    return sum(w*min(float(gap),1) for w,gap in gaps)


def universe(rows, cutoff):
    seen=set()
    out=[]
    for r in rows:
        key=label(r["isin"])
        require(key not in seen, "duplicate historical issuer")
        seen.add(key)
        label(r["name"])
        require(r["venue"]=="NSE" and r["board"]=="Mainboard" and r["stage"]=="RHP"
                and r["sample"]=="development", "wrong evidence pool")
        require(date.fromisoformat(r["week"])+timedelta(days=7)<=date.fromisoformat(r["listed"])<
                date.fromisoformat(r["resolved"])<cutoff.date(),"unknown or future resolution")
        require(count(r["sessions"])==25, "incomplete history")
        loc(r["source"])
        f=features(r)
        gain=float(positive(r["open"])/positive(r["issue"])-1)
        out.append(dict(r, gain=gain, state=regime(f["market"]), features=f))
    return out


def match(rows, target, cap, state, limit=12):
    ranked=sorted(((distance(target,r["features"]),r["isin"],r) for r in rows
                   if state=="pooled" or r["state"]==state), key=lambda v:v[:2])
    chosen=ranked[:limit]
    weeks=len({r["week"] for _,_,r in chosen})
    values=[r["gain"] for _,_,r in chosen]
    result=dict(state=state, available=len(ranked), count=len(chosen), weeks=weeks,
                below=sum(v<0 for v in values), review90=sum(v>=.90 for v in values),
                members=[dict(isin=k,distance=round(d,7),gain=round(r["gain"],8)) for d,k,r in chosen],
                p10=None,p50=None,p90=None,price=None,move=None)
    if len(values)>=10 and weeks>=4:
        q=[quantile(values,t) for t in (.10,.50,.90)]
        v=q[STATES.index(state)] if state in STATES else q[1]
        result.update(p10=q[0],p50=q[1],p90=q[2],move=v,price=round(float(cap)*(1+v),2))
    return result


def trade_window(issue,policy):
    end=stamp(issue["evidence"]["closes"])
    start=end.replace(hour=14,minute=30,second=0,microsecond=0)
    stop=min(end,end.replace(hour=16,minute=0,second=0,microsecond=0))
    if policy.get("personal_cutoff"):
        earlier=stamp(policy["personal_cutoff"])
        require(earlier.date()==end.date(),"wrong personal cutoff date")
        stop=min(stop,earlier)
    return start,stop


def decide(issue,policy,now):
    """The analyst supplies the business assessment. No automatic trade is possible."""
    status=policy["assessment"]
    require(status in ("exclude","review","eligible"),"review financial evidence")
    for text in ("reason","trigger","sector_note","peer_note"):
        label(policy[text])
    start,stop=trade_window(issue,policy)
    minima=dict(zip(FIELDS,RULES[policy["gate"]]))
    checks=[]
    bids=issue["demand"]
    quote=policy.get("fresh_market")
    def fresh(t):
        t=stamp(t)
        require(t<=now,"future observation")
        return t>=start and now-t<=timedelta(minutes=30)
    if not bids or not fresh(bids["at"]):
        checks.append("Await current final-day bids")
    if bids:
        for field,n in minima.items():
            b,o=issue["evidence"]["demand"]["shares"][field]
            if num(b)<n*positive(o):
                checks.append(field.upper()+" below "+str(n)+"×")
    if not quote or not fresh(quote["at"]):
        checks.append("Refresh Nifty and VIX")
    else:
        loc(quote["source"])
        change=num(quote["nifty_day"])
        require(abs(change)<=1,"use decimal daily return")
        if change<=num("-.015") or positive(quote["vix"])>=20:
            checks.append("Market risk limit breached")
    sign=policy.get("reviewed_at")
    if not sign or not fresh(sign) or policy.get("terms_and_news_clear") is not True:
        checks.append("Confirm terms and news")
    if status=="exclude":
        call="Skip"
    elif status=="review":
        call="Watchlist"
    elif now>=stop or stop<=start:
        call="Skip"
        checks.append("Review window closed")
    elif now>=start and not checks:
        call="Apply"
    else:
        call="Conditional Apply"
    return dict(verdict=call,minima=minima,checks=checks,start=start.isoformat(),stop=stop.isoformat())


def evaluate(doc):
    base=batch(doc)
    now=stamp(doc["as_of"])
    snapshot=doc["screen"]
    at=stamp(snapshot["as_of"])
    require(at<=now and now-at<=timedelta(hours=96),"refresh market context")
    loc(snapshot["source"])
    rows=universe(snapshot["history"],now)
    require(all(row["resolved"] < at.date().isoformat() for row in rows),"history newer than screen")
    for r in base["issues"]:
        a=r["evidence"]
        policy=a["policy"]
        require(stamp(policy["assessed_at"])<=now and stamp(policy["assessed_at"])>=at,
                "analyst review must cover the market observation")
        for k in ("peer_source","sector_source"):
            loc(policy[k])
        last=a["annual"][-1]
        profile=("profit" if num(last["pat"])>0 else "loss")+("/in" if num(last["cfo"])>=0 else "/out")
        b=r["band"]["high"]
        size=b["fresh_cr"]+b["sale_cr"]
        target=features(dict(size=size,primary=b["fresh_cr"]/size,profile=profile,
            market=snapshot["nifty"],vix=snapshot["vix"],sector=policy["sector"],family=policy["family"]))
        require(all(row["name"].strip().casefold()!=a["name"].strip().casefold() for row in rows),"issuer also in history")
        scenarios={k:match(rows,target,b["price"],k) for k in STATES}
        tests={k:[match(rows,target,b["price"],k,n)["move"] for n in (10,20)] for k in STATES}
        pooled=match(rows,target,b["price"],"pooled",20)
        r.update(decide(r,policy,now))
        moves=[c["move"] for c in scenarios.values()]
        ordered=None if None in moves else moves==sorted(moves)
        if r["verdict"] in ("Apply","Conditional Apply") and (not ordered or moves[1]<=0):
            r["verdict"]="Watchlist"
            r["checks"].append("Reassess scenario support")
        r.update(scenarios=scenarios,pooled=pooled,stability=tests,
                 ordered=ordered,market_state=regime(target["market"]),features=target)
    return base


def pct(x):
    return "Unavailable" if x is None else f"{x:+.1%}"


def export(src,out):
    payload=src.read_bytes()
    doc=json.loads(payload)
    result=evaluate(doc)
    result["input_sha256"]=hashlib.sha256(payload).hexdigest()
    lines=["# Mainboard listing decisions","", "Review at "+result["as_of"],
           "", "One retail lot at the upper band. These are historical opening scenarios before costs. "
           "No individual success probability, guaranteed exit or 25-session forecast is implied.",
           "", "Bear uses the weak-market 10th percentile, fair the flat-market median and bull the strong-market 90th percentile. "
           "Fair refers to a listing-day scenario.",
           "", "Conditional Apply means wait. On the final day require all four bid thresholds, a Nifty daily move above −1.5%, VIX below 20, and confirmed terms and news. "
           "Use quotes and bids from the review window, no older than 30 minutes. Pass if any requirement remains unconfirmed at the cutoff.",""]
    table=[]
    for r in result["issues"]:
        policy=r["evidence"]["policy"]
        table.append(dict(symbol=r["symbol"],verdict=r["verdict"],cap=r["band"]["high"]["price"],
                    **{k:r["scenarios"][k]["move"] for k in STATES},
                    **{k+"_price":r["scenarios"][k]["price"] for k in STATES},review_from=r["start"],stop=r["stop"]))
        bid=r["demand"]
        text="Bids unavailable" if not bid else "Bids at "+bid["at"]+" · "+" · ".join(k.upper()+" "+format(bid[k],".3f")+"×" for k in FIELDS)
        lines.extend(["## "+r["name"]+" · "+r["verdict"],"",text,"",policy["reason"],"",policy["peer_note"],"",
                      policy["sector_note"],"",policy["trigger"],""])
        if r["verdict"] in ("Apply","Conditional Apply"):
            lines.extend(["Review from "+r["start"]+" until "+r["stop"]+".",
                          " · ".join(k.upper()+" ≥"+str(v)+"×" for k,v in r["minima"].items()),
                          " · ".join(r["checks"]),""])
        for k,s in r["scenarios"].items():
            price="" if s["price"] is None else f" at ₹{s['price']:.2f}"
            lines.append(f"- {k.title()} {pct(s['move'])}{price} ({s['count']} matches, {s['weeks']} weeks)")
        if all(v is not None for v in r["stability"]["fair"]):
            lines.append("Flat-market medians with ten and up to twenty neighbours are "+" and ".join(pct(v) for v in r["stability"]["fair"])+".")
        lines.append("Gross loss at −10% for one allotted lot at the cap is ₹"+format(r["band"]["high"]["loss10_rupees"],",.2f")+". The loss can be larger.")
        if r["ordered"] is False:
            lines.append("Cases cross. Do not treat them as ordered bounds.")
        lines.extend(["","[Terms]("+r["evidence"]["sources"]["terms"]["url"]+") · [Filing]("+r["evidence"]["sources"]["filing"]["url"]+") · [Sector]("+policy["sector_source"]+") · [Peer evidence]("+policy["peer_source"]+")",""])
    history={r["isin"]:r for r in doc["screen"]["history"]}
    neighbors=[]
    for r in result["issues"]:
        for group,v in list(r["scenarios"].items())+[("pooled",r["pooled"])]:
            for rank,m in enumerate(v["members"],1):
                h=history[m["isin"]]
                neighbors.append(dict(symbol=r["symbol"],case=group,rank=rank,**m,
                    **{key:h.get(key) for key in ("name","listed","week","family","market","sector","size","primary","profile","valuation","volume","demand","code20","code30","source")}))
    out.mkdir(parents=True,exist_ok=False)
    with (out/"neighbors.csv").open("w",encoding="utf-8-sig",newline="") as f:
        if neighbors:
            writer=csv.DictWriter(f,fieldnames=list(neighbors[0]))
            writer.writeheader()
            for r in neighbors:
                writer.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v) for k,v in r.items()})
    (out/"decisions.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    (out/"decisions.md").write_text("\n".join(lines),encoding="utf-8")
    with (out/"decisions.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    print("Reviewed",len(table),"offer(s) for research only.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    export(args.input,args.output)
