"""Portable offline checks. All examples are synthetic, never investment evidence."""
from copy import deepcopy
from datetime import date, timedelta
import tempfile
from pathlib import Path
import unittest
import zipfile
import json
import checkpoint as cp
from outcomes import result,batch,wilson
from financials import metrics,peers
from patterns import screen,fisher


def example(price="130",n=25):
    days=[(date(2025,1,1)+timedelta(i)).isoformat() for i in range(n)]
    return dict(id="TEST1",board="Mainboard",venue="NSE",listing=days[0],as_of=days[-1],sessions=days,
      issue_price="100",source="synthetic",issue_source="synthetic",calendar_source="synthetic dates",
      provenance="synthetic-test-fixture",calendar_verified=True,actions_verified=True,open_verified=True,
      rows=[dict(date=d,open=price,high=price,low=price,close=price,status="trade",factor_num=1,
                 factor_den=1,series="EQ") for d in days])


def peer(i):
    return dict(industry="cement",model="integrated",segment="bulk",stage="mature",scope="consolidated",
        accounting="Ind_AS",lease_policy="capitalized",period_kind="FY",unit="INR_cr",basis="filed",
        id=str(i),group=str(i),family="operating",period_end="2024-03-31",available_at="2024-06-01T10:00:00+05:30",
        scale=120,direct=True,ratios={"fcf_margin":i/100},source="synthetic")


def statement():
    return dict(family="operating",industry="cement",period_kind="FY",unit="INR_cr",scope="consolidated",
      reconciled=True,years=[dict(fy=2020+i,pat=10,ebitda=20,cfo=8,cash_capex=11,
      revenue=s,receivables=10,inventory=10,cogs=70,payables=5,purchases=50)
      for i,s in enumerate([100,110,121])])


def flag(i):
    return dict(id=str(i),board="Mainboard",platform="MAIN",stage="prebook",scope="full",split="train",
       available_at="2024-01-01T10:00:00+05:30",cutoff="2024-02-01T10:00:00+05:30",
       resolved_at="2024-04-01T10:00:00+05:30",train_end="2024-05-01T10:00:00+05:30",
       label20="S" if i%2 else "F1",label30="F2",flags={"example":i%3==1})


class TestPaths(unittest.TestCase):
    def test_equal30(self):
        self.assertEqual(result(example())["group"],"BOTH")
    def test_equal20(self):
        self.assertEqual(result(example("120"))["group"],"ONLY20")
    def test_unrounded(self):
        self.assertEqual(result(example("119.99999"))["label20"],"F2")
    def test_recovery(self):
        x=example("140")
        x["rows"][11].update(low="118",close="119")
        a=result(x)
        self.assertEqual((a["group"],a["first_breach20"],a["endpoint_rule30"],a["relaxed_rule30"]),
                         ("NEITHER",12,True,True))
    def test_30fade_only(self):
        x=example()
        x["rows"][-1].update(low="120",close="120")
        self.assertEqual(result(x)["group"],"ONLY20")
    def test_intraday(self):
        x=example()
        x["rows"][0]["low"]="112"
        self.assertEqual((result(x)["label30"],result(x)["low_rule20"]),("S",False))
    def test_issue_below(self):
        self.assertEqual(result(example("99"))["label30"],"F3")
    def test_listing_day_counts(self):
        x=example()
        x["rows"][0].update(low="100",close="110")
        self.assertEqual(result(x)["label20"],"F1")
    def test_partial(self):
        self.assertEqual(result(example(n=24))["group"],"PENDING")
    def test_extended_window(self):
        x=example(n=40)
        x["rows"][25].update(low="110",close="115")
        a=result(x)
        self.assertEqual((a["group"],a["after_listing_rule20"],a["close40_pct"]),("BOTH",False,30.0))
    def test_extended_gap(self):
        x=example(n=40)
        x["rows"].pop(26)
        a=result(x)
        self.assertEqual((a["group"],a["extension26"]),("BOTH","OK"))
        self.assertTrue(a["extension40"].startswith("NC"))
    def test_missing(self):
        x=example()
        x["rows"].pop(1)
        self.assertEqual(result(x)["group"],"NC")
    def test_no_trade(self):
        x=example()
        x["rows"][2].update(status="no_trade",no_trade_ref="fixture")
        a=result(x)
        self.assertEqual((a["group"],a["carry_label30"]),("NC","S"))
    def test_split(self):
        x=example()
        for r in x["rows"][6:]:
            r.update(open="65",high="65",low="65",close="65",factor_num=2)
        self.assertEqual(result(x)["group"],"NC")
        x["rows"][6]["action_ref"]="2 for 1"
        self.assertEqual(result(x)["group"],"BOTH")
    def test_duplicate(self):
        x=example()
        x["rows"].append(x["rows"][5])
        self.assertEqual(result(x)["group"],"NC")
    def test_series(self):
        x=example()
        x["rows"][-1]["series"]="SM"
        self.assertEqual(result(x)["series_changes"],[25])
    def test_prev(self):
        x=example()
        x["rows"][1]["prev_close"]="1"
        self.assertEqual(result(x)["group"],"NC")
    def test_ohlc(self):
        x=example()
        x["rows"][2]["high"]="129"
        self.assertEqual(result(x)["group"],"NC")
    def test_zero(self):
        self.assertEqual(result(example("0"))["group"],"NC")
    def test_batch(self):
        x=example()
        y=example("126")
        y["id"]="OTHER"
        s=batch([x,y])["rates_by_provenance"]
        self.assertEqual([r["sustain"]["k"] for r in s[:2]],[2,1])
        self.assertIsNone(wilson(0,0)["rate"])
        self.assertRaises(ValueError,batch,[x,x])
    def test_synthetic(self):
        y=example()
        y.update(id="OTHER",provenance="official-exchange-listing-history")
        self.assertRaises(ValueError,batch,[example(),y])


class TestFinance(unittest.TestCase):
    def test_periods(self):
        m=metrics(statement())["ratios"]
        self.assertAlmostEqual(m["revenue_cagr"],0.1)
        self.assertAlmostEqual(m["cfo_pat_3y"],.8)
        self.assertEqual(m["fcf_cr"],-3)
    def test_no_negative_pat_multiple(self):
        x=statement()
        x["years"][-1]["pat"]=-30
        self.assertNotIn("cfo_pat_3y",metrics(x)["ratios"])
    def test_bank(self):
        x=statement()
        x.update(industry="bank")
        self.assertFalse(metrics(x)["ratios"])
    def test_bad_scope(self):
        x=statement()
        x["reconciled"]=False
        self.assertRaises(ValueError,metrics,x)
    def test_peer(self):
        c=[peer(i) for i in range(1,6)]
        c[3]["industry"]="quick-commerce"
        c[4]["available_at"]="2026-06-01T10:00:00+05:30"
        a=peers(peer(0),c,"fcf_margin","2025-01-01T10:00:00+05:30")
        self.assertEqual((a["n"],a["median"]),(3,.02))
        self.assertIn("industry",a["rejected"]["4"])
        self.assertIsNone(peers(peer(0),c[1:],"fcf_margin","2025-01-01T10:00:00+05:30")["median"])
    def test_fisher(self):
        self.assertAlmostEqual(fisher(1,9,11,3),.00275945618522)
    def test_screen(self):
        a=screen([flag(i) for i in range(18)])
        self.assertEqual(len(a),6)
        self.assertTrue(all(r["q_by"]>=r["q"]>=r["p"] for r in a))
        self.assertTrue(all(not r["candidate_only"] for r in a))
    def test_stages(self):
        x=flag(1)
        y=dict(x,stage="final",label30="S")
        self.assertRaises(ValueError,screen,[x,y])
    def test_holdout(self):
        x=flag(1)
        x["split"]="holdout"
        self.assertRaises(ValueError,screen,[x])
    def test_lookahead(self):
        x=flag(1)
        x["resolved_at"]="2026-01-01T10:00:00+05:30"
        self.assertRaises(ValueError,screen,[x])


class TestRecovery(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.base=Path(d.name)
        self.root=self.base/"run"
        f=self.base/"M.md"
        f.write_text("synthetic",encoding="utf-8")
        cp.init(self.root,f,"P0")
        (self.root/"x.csv").write_text("id,price\nA,2\n",encoding="utf-8")
    def test_resume(self):
        cp.commit(self.root,"P0","P1",["x.csv"],"checked")
        (self.root/"orphan").write_text("crash")
        self.assertEqual(cp.verify(self.root)["next"],"P1")
        self.assertRaises(ValueError,cp.commit,self.root,"P0","P1",["x.csv"],"checked")
        z=self.base/"copy.zip"
        cp.bundle(self.root,z)
        with zipfile.ZipFile(z) as f:
            self.assertNotIn("orphan",f.namelist())
            f.extractall(self.base/"restored")
        self.assertEqual(cp.verify(self.base/"restored")["next"],"P1")
    def test_tamper(self):
        cp.commit(self.root,"P0","P1",["x.csv"],"checked")
        (self.root/"x.csv").write_text("id,price\nA,3\n")
        self.assertRaises(ValueError,cp.verify,self.root)
    def test_path(self):
        self.assertRaises(ValueError,cp.commit,self.root,"P0","P1",["../M.md"],"checked")
    def test_no_overwrite(self):
        cp.commit(self.root,"P0","P1",["x.csv"],"checked")
        self.assertRaises(ValueError,cp.commit,self.root,"P1","P2",["x.csv"],"checked")


if __name__=="__main__":
    unittest.main()
