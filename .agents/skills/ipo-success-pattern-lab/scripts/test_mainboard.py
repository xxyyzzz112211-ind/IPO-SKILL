"""Offline exercises for the point-in-time evaluator."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from mainboard import batch, export, nse_terms

ROOT=Path(__file__).resolve().parents[1]


class Mainboard(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((ROOT/'assets/synthetic-mainboard.json').read_text())
        self.row=self.doc["issues"][0]

    def result(self):
        return batch(self.doc)["issues"][0]

    def invalid(self):
        with self.assertRaises(ValueError):
            self.result()

    def test_floors_and_lot(self):
        b=self.result()["band"]["high"]
        self.assertEqual((b["price20"],b["price30"],b["lot_rupees"]),(120,130,1000))
        self.assertEqual(b["post_value_cr"],120)
        self.assertEqual(b["pe"],20)
        self.assertIsNone(self.result()["probabilities"])

    def test_mixed_offer(self):
        self.assertEqual(self.result()["band"]["high"]["sale_cr"],10)
        self.assertEqual(self.result()["band"]["low"]["fresh_cr"],20)
        self.assertEqual(self.result()["demand"]["total"],1.25)

    def test_unchanged_equity(self):
        self.row["fresh"]={"shares":0}
        self.assertEqual(self.result()["band"]["high"]["dilution"],0)
        self.assertIn("No fresh capital",self.result()["flags"])

    def test_scope(self):
        for k,v in [("board","SME"),("security","InvIT"),("business_type","bank")]:
            with self.subTest(k=k):
                old=self.row[k];self.row[k]=v;self.invalid();self.row[k]=old

    def test_duplication(self):
        self.doc["issues"].append(copy.deepcopy(self.row));self.invalid()

    def test_time(self):
        self.row["demand"]["at"]="2026-12-22T14:00:00+05:30";self.invalid()

    def test_after_close(self):
        self.doc["as_of"]="2027-01-08T12:00:00+05:30";self.invalid()

    def test_dimensions(self):
        for k,v in [("lot",0),("low",101),("low","NaN"),("lot",1.5),("pre_shares",-1)]:
            old=self.row[k];self.row[k]=v;self.invalid();self.row[k]=old

    def test_loss(self):
        self.row["annual"][-1].update(eps=-3,pat=-5)
        self.assertIsNone(self.result()["band"]["low"]["pe"])
        self.assertIsNone(self.result()["metrics"]["cfo_pat"])

    def test_comparability(self):
        self.row["comparable_years"]=1
        self.assertIsNone(self.result()["metrics"]["sales_growth"])

    def test_bid_totals(self):
        self.row["demand"]["shares"]["total"][0]+=1;self.invalid()

    def test_no_bids(self):
        self.row["demand"]=None
        self.row.update(opens="2026-12-23T10:00:00+05:30",closes="2026-12-25T17:00:00+05:30")
        self.assertEqual(self.result()["phase"],"pre-open")
        self.assertIsNone(self.result()["demand"])

    def test_source(self):
        self.row["sources"]["terms"]["observed"]="2027-01-01T10:00:00+05:30";self.invalid()

    def test_empty_source(self):
        del self.row["sources"]["terms"];self.invalid()

    def test_multiple_inputs(self):
        self.row["fresh"]["shares"]=5;self.invalid()

    def test_output(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"run";src=ROOT/"assets/synthetic-mainboard.json"
            export(src,out)
            self.assertEqual(len(list(out.iterdir())),3)
            with self.assertRaises(FileExistsError):export(src,out)

    def test_adapter(self):
        a=json.loads((ROOT/"assets/synthetic-nse.json").read_text())
        r=nse_terms(a["summary"],a["detail"])
        self.assertEqual(r["lot"],10)
        self.assertEqual(r["demand"]["shares"]["total"],["125","100"])
        a["summary"]["noOfSharesBidcons"]=126
        with self.assertRaises(ValueError):nse_terms(a["summary"],a["detail"])
