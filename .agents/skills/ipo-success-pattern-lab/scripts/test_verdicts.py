"""Synthetic tests for provisional and final-day policy decisions."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from verdicts import evaluate, export, quantile, regime

ROOT=Path(__file__).resolve().parents[1]
SAMPLE=ROOT/"assets/synthetic-verdicts.json"


class Decisions(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads(SAMPLE.read_text())
        self.a=self.doc["issues"][0]
        self.p=self.a["policy"]
        self.h=self.doc["screen"]["history"]

    def result(self):
        return evaluate(self.doc)["issues"][0]

    def call(self):
        return self.result()["verdict"]

    def ready(self):
        self.doc["as_of"]="2026-12-22T15:00:00+05:30"
        self.doc["screen"]["as_of"]="2026-12-21T15:30:00+05:30"
        self.p["assessed_at"]="2026-12-22T14:55:00+05:30"
        self.p["reviewed_at"]="2026-12-22T14:56:00+05:30"
        self.p["terms_and_news_clear"]=True
        self.p["fresh_market"]={"at":self.p["reviewed_at"],"nifty_day":-.002,"vix":14,"source":"https://example.org/index"}
        self.a["sources"]["demand"]["observed"]=self.p["reviewed_at"]
        self.a["demand"]={"at":self.p["reviewed_at"],"shares":{"qib":[200,40],"nii":[60,20],"small_nii":[20,10],"big_nii":[40,10],"retail":[40,40],"total":[300,100]}}

    def test_pending(self):
        self.assertEqual(self.call(),"Conditional Apply")
        self.assertIsNone(self.result()["probabilities"])

    def test_exact(self):
        self.ready()
        self.assertEqual(self.call(),"Apply")
        self.p["gate"]="strict"
        self.assertEqual(self.call(),"Conditional Apply")

    def test_outside(self):
        self.ready()
        self.doc["as_of"]="2026-12-22T16:00:00+05:30"
        self.assertEqual(self.call(),"Skip")

    def test_analyst(self):
        self.ready()
        for status,want in [("exclude","Skip"),("review","Watchlist")]:
            self.p["assessment"]=status
            self.assertEqual(self.call(),want)

    def test_signoff(self):
        self.ready()
        self.p["terms_and_news_clear"]=False
        self.assertEqual(self.call(),"Conditional Apply")

    def test_risk(self):
        self.ready()
        for k,v in [("nifty_day",-.015),("vix",20)]:
            self.ready()
            self.p["fresh_market"][k]=v
            self.assertEqual(self.call(),"Conditional Apply")

    def test_stale(self):
        self.ready()
        self.a["demand"]["at"]="2026-12-22T14:29:00+05:30"
        self.assertEqual(self.call(),"Conditional Apply")

    def test_unconfirmed(self):
        self.ready()
        self.p["personal_cutoff"]="2026-12-22T14:55:00+05:30"
        self.assertEqual(self.call(),"Skip")

    def test_small(self):
        self.ready()
        self.h.pop()
        self.assertIsNone(self.result()["scenarios"]["bull"]["price"])
        self.assertEqual(self.call(),"Watchlist")

    def test_nonpositive(self):
        self.ready()
        for r in self.h:
            if r["market"]==0:r["open"]=95
        self.assertEqual(self.call(),"Watchlist")

    def test_bad_sample(self):
        for k,v in [("sample","holdout"),("stage","Draft"),("venue","BSE"),("sessions",24),("resolved","2026-12-30")]:
            prev=self.h[0][k];self.h[0][k]=v
            with self.assertRaises(ValueError):self.call()
            self.h[0][k]=prev

    def test_week_concentration(self):
        for v in self.h:v["week"]="2025-01-01"
        self.assertIsNone(self.result()["ordered"])

    def test_duplicate(self):
        self.h.append(copy.deepcopy(self.h[0]))
        with self.assertRaises(ValueError):self.call()

    def test_cutoffs(self):
        self.assertEqual([regime(x) for x in [-.01,0,.01]],["bear","fair","bull"])
        self.assertAlmostEqual(quantile([0,1,2,3],.1),.3)

    def test_future(self):
        self.ready()
        self.p["reviewed_at"]="2026-12-22T15:01:00+05:30"
        with self.assertRaises(ValueError):self.call()

    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            dst=Path(d)/"output";export(SAMPLE,dst)
            self.assertEqual(len(list(dst.iterdir())),4)
            with self.assertRaises(FileExistsError):export(SAMPLE,dst)
