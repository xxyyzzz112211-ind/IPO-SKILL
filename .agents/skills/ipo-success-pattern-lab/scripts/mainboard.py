"""Evidence-led Indian Mainboard IPO review. Local inputs only. Python 3.10+."""
import argparse
import csv
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlsplit

IST = timezone(timedelta(hours=5, minutes=30))
CR = D(10**7)
FIELDS = ("revenue", "pat", "eps", "cfo", "debt", "equity")
CATEGORIES = {"1":"qib", "2":"nii", "2.1":"big_nii", "2.2":"small_nii", "3":"retail", None:"total"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def num(value):
    require(isinstance(value, (int, float, str, D)) and not isinstance(value, bool), "number required")
    x = D(str(value))
    require(x.is_finite() and abs(x) < D("1e18"), "invalid number")
    return x


def positive(value):
    v = num(value)
    require(v > 0, "positive number required")
    return v


def count(value):
    v = positive(value)
    require(v == int(v), "whole units required")
    return int(v)


def rounded(x, digits=4):
    return float(x.quantize(D(1).scaleb(-digits), rounding=ROUND_HALF_UP)) if x is not None else None


def ratio(a, b):
    return a/b if b > 0 else None


def stamp(s):
    d = datetime.fromisoformat(s)
    require(d.utcoffset() is not None, "timestamp needs offset")
    return d.astimezone(IST)


def label(s):
    require(isinstance(s, str) and s.strip() and s[0] not in "=+@-" and
            not any(t in s for t in "\r\n|<>"), "plain text required")
    return s


def loc(s):
    u = urlsplit(s)
    require(u.scheme == "https" and u.hostname and not u.username and not u.password and
            not re.search(r"(?i)(token|secret|key|auth)=", u.query) and not re.search(r"[\s<>]",s),
            "use a public source link without credentials")
    return s


def nse_terms(summary, detail):
    """Normalize a saved NSE equity row and the matching issue-detail JSON object."""
    sym = summary["symbol"]
    require((summary.get("segment"),summary["series"]) in (("Equity","EQ"),(None,"Equity")),
            "not a Mainboard equity offer")
    require(sym == detail["issueInfo"]["symbol"] == detail["companyName"], "symbol mismatch")
    info = {r["title"]:r["value"] for r in detail["issueInfo"]["dataList"]}
    require(info["Symbol"] == sym, "wrong offer")
    dates = [summary[x] for x in ("issueStartDate","issueEndDate")]
    require(info["Issue Period"].strip()==" to ".join(dates), "dates disagree")
    def dt(day):
        return datetime.strptime(day,"%d-%b-%Y").replace(tzinfo=IST)
    def band(s):
        return [num(v) for v in re.findall(r"\d+(?:\.\d+)?", s)]
    prices = band(info["Price Range"])
    require(prices == band(summary["issuePrice"]) and len(prices)==2, "band mismatch")
    lot = count(re.match(r"[\d,]+",info["Bid Lot"]).group().replace(",",""))
    require(info["IPO Market Timings"].strip()=="10.00 a.m. to 5.00 p.m.", "review exchange hours")
    upi = info["Cut-off time for UPI Mandate Confirmation"]
    require(dates[1] in upi and "5:00 PM" in upi,"review UPI cut-off")
    terms = dict(symbol=sym, name=summary["companyName"], board="Mainboard", security="Equity",
                 opens=dt(dates[0]).replace(hour=10).isoformat(), closes=dt(dates[1]).replace(hour=17).isoformat(),
                 low=str(prices[0]), high=str(prices[1]), lot=lot, issue_size=info["Issue Size"].strip('"'),
                 upi_ist="17:00 on closing day", demand=None)
    if summary["status"] == "Forthcoming":
        return terms
    require(summary["status"]=="Active", "in-book data only")
    cat = detail["activeCat"]
    at = datetime.strptime(cat["updateTime"], "Updated as on %d-%b-%Y %H:%M:%S").replace(tzinfo=IST)
    bids = {}
    for row in cat["dataList"]:
        key = row["srNo"]
        if key not in CATEGORIES:
            continue
        name = CATEGORIES[key]
        require(name not in bids, "duplicate bid row")
        prefix = {"qib":"Qualified Institutional", "nii":"Non Institutional", "retail":"Retail Individual",
                  "small_nii":"Non Institutional", "big_nii":"Non Institutional", "total":"Total"}
        require(row["category"].startswith(prefix[name]), "check category definitions")
        if key in ("2.1","2.2"):
            require(("more than Ten Lakh" if key=="2.1" else "more than Two Lakh") in row["category"], "check NII buckets")
        bids[name] = [str(row["noOfSharesBid"]),str(row["noOfShareOffered"])]
    require(num(bids["total"][0])==num(summary["noOfSharesBidcons"]) and
            num(bids["total"][1])==num(summary["noOfShareOfferedcons"]), "refresh summary and detail together")
    terms["demand"] = dict(at=at.isoformat(), shares=bids)
    return terms


def bid_snapshot(data, start, end, cutoff):
    if data is None:
        return None
    at = stamp(data["at"])
    require(start <= at <= cutoff and at <= end, "bid time outside window")
    s = data["shares"]
    require(set(s)==set(CATEGORIES.values()),"supply consolidated counts for all categories")
    out = dict(at=at.isoformat(),age_hours=round((cutoff-at).total_seconds()/3600,1))
    for name,(bid,offered) in s.items():
        b, o = num(bid), count(offered)
        require(b >= 0 and b == int(b), "invalid bid quantity")
        out[name] = rounded(b/o,6)
    for k in (0,1):
        require(num(s["small_nii"][k])+num(s["big_nii"][k])==num(s["nii"][k]), "NII mismatch")
        require(sum(num(s[j][k]) for j in ("qib","nii","retail"))==num(s["total"][k]),
                "category total differs, inspect reservations")
    return out


def offer_component(o, price):
    require(len(o)==1 and set(o)<= {"shares","crore"}, "provide shares or crore")
    if "shares" in o:
        q = num(o["shares"])
        require(q>=0 and q==int(q),"invalid shares")
        return q*price/CR, q
    cash = num(o["crore"])
    require(cash>=0,"negative proceeds")
    return cash,cash*CR/price


def evaluate(row, cutoff):
    require(row["board"]=="Mainboard" and row["security"]=="Equity", "mainboard equity only")
    require(re.fullmatch(r"[A-Z0-9&-]{1,25}",row["symbol"]),"invalid symbol")
    require(row["business_type"]=="operating", "route regulated financial firms to sector analysis")
    require(row["scope"] in ("consolidated","standalone","restated","mixed"), "specify reporting scope")
    for key in ("name","business","risk","review","proceeds","change","peer_note","limitations"):
        label(row[key])
    start, end = stamp(row["opens"]),stamp(row["closes"])
    require(start < end and cutoff < end, "outside pre-close scope, use the post-close route")
    phase = "pre-open" if cutoff < start else "in book"
    sources = row["sources"]
    require({"terms","financials","capital","filing","risk"}<=set(sources), "source missing")
    for key,ref in sources.items():
        label(key)
        loc(ref["url"])
        label(ref["where"])
        require(stamp(ref["observed"])<=cutoff,"future source")
    low,high,lot=positive(row["low"]),positive(row["high"]),count(row["lot"])
    require(low<=high, "inverted band")
    history = row["annual"]
    require(len(history)==3,"three full years required")
    years=[count(a["fy"]) for a in history]
    require(years==list(range(years[0],years[0]+3)) and years[-1]<=cutoff.year,
            "invalid years")
    require(datetime(years[-1],3,31,23,59,tzinfo=IST)<cutoff,"future accounts")
    h=[{k:num(a[k]) for k in FIELDS} for a in history]
    require(all(a["revenue"]>0 and a["debt"]>=0 for a in h),"invalid accounts")
    latest, prior = h[-1], h[-2]
    comparable = row["comparable_years"]
    require(comparable in (1,2,3) and type(comparable) is int,"invalid comparable window")
    cash=sum(a["cfo"] for a in h[-comparable:])
    profit=sum(a["pat"] for a in h[-comparable:])
    metrics = dict(sales_growth=rounded(latest["revenue"]/prior["revenue"]-1,6) if comparable>=2 else None,
        pat_growth=rounded(ratio(latest["pat"]-prior["pat"],prior["pat"]),6) if comparable>=2 else None,
        margin=rounded(latest["pat"]/latest["revenue"],6),
        debt_equity=rounded(ratio(latest["debt"],latest["equity"])),
        cfo_pat=rounded(ratio(latest["cfo"],latest["pat"])),
        window_cfo_pat=rounded(ratio(cash,profit)),window_years=comparable)
    pre=count(row["pre_shares"])
    scenarios={}
    for edge,p in [("low",low),("high",high)]:
        fresh,added=offer_component(row["fresh"],p)
        sale,_=offer_component(row["sale"],p)
        require(fresh+sale>0 and sale<=p*pre/CR,"invalid sale or offer")
        market=(pre+added)*p/CR
        scenarios[edge] = dict(price=rounded(p),lot_rupees=rounded(p*lot,2),fresh_cr=rounded(fresh),
            sale_cr=rounded(sale),sale_fraction=rounded(sale/(sale+fresh),6),post_value_cr=rounded(market),
            dilution=rounded(added/(pre+added),6),pe=rounded(ratio(p,latest["eps"])),
            post_value_pat=rounded(ratio(market,latest["pat"])),
            price20=rounded(p*D("1.20")),price30=rounded(p*D("1.30")),loss10_rupees=rounded(p*lot/10,2))
    peer=row.get("peer_pe")
    if peer is not None:
        require("peer" in sources,"missing peer evidence")
        peer=positive(peer)
    demand=bid_snapshot(row["demand"],start,end,cutoff)
    if demand:
        require("demand" in sources and stamp(sources["demand"]["observed"])>=stamp(demand["at"]),
                "missing or inconsistent demand evidence")
    flags=[]
    if latest["cfo"]<0:flags.append("Operating cash outflow")
    if latest["eps"]<=0:flags.append("Earnings multiple unavailable")
    if comparable<3:flags.append("Limited accounting comparability")
    if metrics["sales_growth"] is not None and metrics["sales_growth"]<0:flags.append("Sales contracted")
    if scenarios["high"]["fresh_cr"]==0:flags.append("No fresh capital")
    if phase=="in book" and not demand:flags.append("Demand missing")
    if demand and demand["age_hours"]>=24:flags.append("Bids more than a day old")
    return dict(symbol=row["symbol"],name=row["name"],phase=phase,metrics=metrics,band=scenarios,
                peer_pe=rounded(peer),flags=flags,demand=demand,probabilities=None,
                forecast_status="Withheld, no validated prediction model",result25="PENDING",
                next_review=row["opens"] if phase=="pre-open" else row["closes"],evidence=row)


def batch(doc):
    cutoff=stamp(doc["as_of"])
    rows=[evaluate(x,cutoff) for x in doc["issues"]]
    require(rows and len({x["symbol"] for x in rows})==len(rows) and
            len({x["name"].casefold() for x in rows})==len(rows), "empty or duplicate offers")
    return dict(as_of=cutoff.isoformat(),issues=rows)


def display(v,kind=""):
    if v is None:return "—"
    return f"{v:.1%}" if kind=="%" else f"{v:,.2f}"+kind


def report(result):
    lines=["# Mainboard IPO review", "", "Research cutoff "+result["as_of"],
           "", "The band is provisional. A 20% or 30% outcome requires the listing open and all 25 closes from listing day to meet the same floor at the final issue price. These calculations are scenarios. Probabilities are withheld.", ""]
    for item in result["issues"]:
        e=item["evidence"];a=e["annual"][-1];m=item["metrics"];b=item["band"];q=item["demand"]
        lines.extend(["## "+e["name"]+" · "+item["phase"],"", e["business"],"",
            f"Window {e['opens']} to {e['closes']}. Lot {e['lot']} shares. Next review {item['next_review']}.","",
            f"FY{a['fy']} revenue ₹{a['revenue']} cr, PAT ₹{a['pat']} cr and operating cash ₹{a['cfo']} cr. "
            f"Sales growth {display(m['sales_growth'],'%')}, PAT margin on sales {display(m['margin'],'%')}, "
            f"cash / profit over {m['window_years']} years {display(m['window_cfo_pat'],'×')}.",
            "",e["proceeds"],"",e["change"],"",
            "| Price ₹ | Lot ₹ | Price / EPS | Equity / PAT | 20% ₹ | 30% ₹ | 10% loss per lot ₹ |",
            "|---:|---:|---:|---:|---:|---:|---:|"])
        for v in b.values():
            lines.append("| "+" | ".join(display(v[k]) for k in ["price","lot_rupees","pe","post_value_pat","price20","price30","loss10_rupees"])+" |")
        lines.extend(["",e["peer_note"],"", "The filing peer average is "+display(item["peer_pe"],"×")+".",""])
        if q:
            lines.append("Consolidated bidding at "+q["at"]+" · "+" · ".join(k.upper()+" "+display(q[k],"×") for k in ("qib","nii","retail","total"))+". Provisional.")
        else:
            lines.append("Bidding has yet to start." if item["phase"]=="pre-open" else "Demand unavailable.")
        lines.extend(["",e["risk"],"",e["review"],"",e["limitations"],"",
                      " · ".join("["+k+" ("+r["where"]+")]("+r["url"]+")" for k,r in e["sources"].items()),""])
    return "\n".join(lines)


def export(src,out):
    payload=src.read_bytes()
    result=batch(json.loads(payload))
    result["input_sha256"]=hashlib.sha256(payload).hexdigest()
    rows=[]
    for r in result["issues"]:
        for edge,b in r["band"].items():
            rows.append(dict(symbol=r["symbol"],stage=r["phase"],edge=edge,**b,**r["metrics"],
                **{k:(r["demand"] or {}).get(k) for k in ["at","qib","nii","retail","total"]}))
    out.mkdir(parents=True,exist_ok=False)
    (out/"review.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    (out/"review.md").write_text(report(result),encoding="utf-8")
    with (out/"scenarios.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(f"Reviewed {len(result['issues'])} Mainboard IPOs. No forecasts or account actions.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    export(args.input,args.output)
