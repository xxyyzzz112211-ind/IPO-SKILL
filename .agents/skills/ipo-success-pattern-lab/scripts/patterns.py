"""Training screen for pre-frozen binary rules, exact Fisher tests and BH adjustment."""
import argparse
from collections import defaultdict
from datetime import datetime
from math import comb
from pathlib import Path
import json
from outcomes import wilson, require


def fisher(a,b,c,d):
    r,s,k=a+b,c+d,a+c
    w=comb(r,a)*comb(s,c)
    weights=(comb(r,i)*comb(s,k-i) for i in range(max(0,k-s),min(r,k)+1))
    return sum(j for j in weights if j<=w)/comb(r+s,k)


def bh(rows):
    best=1.0
    harmonic=sum(1/i for i in range(1,len(rows)+1))
    for i,r in reversed(list(enumerate(sorted(rows,key=lambda x:x["p"]),1))):
        best=min(best,r["p"]*len(rows)/i)
        r["q"]=best
        r["q_by"]=min(1.0,harmonic*best)
        r["candidate_only"]=(min(r["cells"])>=10 and best<0.10 and r["lift"] is not None and r["lift"]>1)


def screen(rows):
    require(isinstance(rows,list) and rows,"empty study")
    strata=defaultdict(list)
    seen=set()
    identities={}
    limits={}
    for r in rows:
        require(r["split"]=="train" and r["scope"]=="full" and r["stage"] in ("prebook","final"),
                "training rows from full cohort only")
        require(r["board"] in ("SME","Mainboard") and r["platform"] in
                (("NSE","BSE") if r["board"]=="SME" else ("MAIN",)), "bad board or platform")
        unique=(r["id"],r["stage"])
        require(unique not in seen,"duplicate observation")
        seen.add(unique)
        known,cut,resolved,train_end=[datetime.fromisoformat(r[k]) for k in
                   ("available_at","cutoff","resolved_at","train_end")]
        require(all(t.utcoffset() is not None for t in (known,cut,resolved,train_end))
                and known<=cut<resolved<=train_end,"timeline leakage")
        pair=(r["label20"],r["label30"])
        require(pair in (("S","S"),("S","F1"),("S","F2"),("F1","F1"),("F1","F2"),
                         ("F2","F2"),("F3","F3")),"invalid outcome pair or NC")
        identity=(r["board"],r["platform"],pair,resolved)
        require(identities.setdefault(r["id"],identity)==identity,"inconsistent offer across stages")
        require(limits.setdefault(r["board"],train_end)==train_end,"inconsistent training limit")
        require(isinstance(r["flags"],dict) and r["flags"] and all(v is None or type(v) is bool for v in r["flags"].values()),"need Boolean flags or null")
        strata[(r["board"],r["platform"],r["stage"])].append(r)
    results=[]
    for (board,platform,stage),data in strata.items():
        keys=sorted(data[0]["flags"])
        require(all(sorted(r["flags"])==keys for r in data),"include every rule or explicit null")
        for t in (20,30):
            for target in ("pop","hold_given_pop","sustain"):
                eligible=[r for r in data if target!="hold_given_pop" or r[f"label{t}"] in ("S","F1")]
                for name in keys:
                    usable=[r for r in eligible if r["flags"][name] is not None]
                    cells=[0]*4
                    for r in usable:
                        y=r[f"label{t}"] in (("S","F1") if target=="pop" else ("S",))
                        cells[2*int(not r["flags"][name])+int(not y)]+=1
                    a,b,c,d=cells
                    n=len(usable)
                    base=wilson(a+c,n)
                    met=wilson(a,a+b)
                    results.append(dict(board=board,platform=platform,stage=stage,threshold=t,
                        target=target,rule=name,cells=cells,missing=len(eligible)-n,
                        base=base,met=met,unmet=wilson(c,c+d),share_success_meeting=wilson(a,a+c),
                        share_failure_meeting=wilson(b,b+d),p=fisher(a,b,c,d),
                        lift=met["rate"]/base["rate"] if base["rate"] and a+b else None))
    bh(results)
    return results


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    a=p.parse_args()
    print(json.dumps(screen(json.loads(a.input.read_text(encoding="utf-8-sig"))),indent=2,allow_nan=False))
