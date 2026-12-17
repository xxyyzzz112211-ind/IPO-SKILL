"""Synthetic input only. No exchange records or real identifiers."""
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from review_bhavcopy import review

HEADER = ("TradDt,Sgmt,Src,ISIN,TckrSymb,SctySrs,OpnPric,HghPric,LwPric,"
          "ClsPric,LastPric,PrvsClsgPric,TtlTradgVol\n")


class ReviewTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "fixture.json"
        self.spec = dict(listing="2025-01-01", venue="NSE", symbol="FIXTURE",
                         isin="IN0000000000", calendar_ref="synthetic", sessions=[])

    def daily(self, offset=0, *, zipped=False, duplicate=False, **changes):
        day = (date(2025,1,1)+timedelta(days=offset)).isoformat()
        fields = dict(zip(HEADER.strip().split(","),
                          [day,"CM",self.spec["venue"],self.spec["isin"],"FIXTURE","EQ",
                           "125","135","119","120.00","131","120","1000"]))
        fields.update(changes)
        contents = HEADER + (",".join(fields.values())+"\n") * (2 if duplicate else 1)
        path = self.root / (day + (".zip" if zipped else ".csv"))
        if zipped:
            with zipfile.ZipFile(path,"x") as archive:
                archive.writestr("one.csv",contents)
        else:
            path.write_text(contents)
        self.spec["sessions"].append(dict(date=day, locator="synthetic fixture",
                                          file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))

    def read(self):
        self.path.write_text(json.dumps(self.spec))
        return review(self.path)

    def test_separate_close_and_last(self):
        self.daily(zipped=True)
        record = self.read()["records"][0]
        self.assertEqual(record["close"], "120.00")
        self.assertEqual(record["last_trade"], "131")
        self.assertTrue(record["last_differs"])
        self.assertEqual(record["csv_record"], 2)

    def test_bse_and_nonconsecutive_dates(self):
        self.spec["venue"]="BSE"
        self.daily()
        self.daily(3)
        report = self.read()
        self.assertEqual((report["extracted"],report["sessions_missing_to_25"]), (2,23))
        self.assertFalse(report["certified"])

    def test_series_and_discontinuity(self):
        self.daily(SctySrs="SM")
        self.daily(1, SctySrs="ST", PrvsClsgPric="90")
        self.assertEqual(len(self.read()["records"][1]["flags"]),2)

    def test_missing_day_not_spliced(self):
        self.daily()
        self.spec["sessions"].append(dict(date="2025-01-02"))
        self.daily(2)
        r = self.read()
        self.assertEqual((r["expected"],r["extracted"],r["flagged"]),(3,2,2))

    def test_duplicate_rejected(self):
        self.daily(duplicate=True)
        self.assertEqual(self.read()["extracted"],0)

    def test_tampering(self):
        self.daily()
        self.spec["sessions"][0]["sha256"]="0"*64
        self.assertIn("digest",self.read()["records"][0]["flags"][0])

    def test_wrong_date_venue_and_identity(self):
        self.daily(0, TradDt="2024-01-01")
        self.daily(1, Src="BSE")
        self.daily(2, TckrSymb="OTHER")
        self.daily(3, ISIN="IN1111111111")
        self.assertEqual(self.read()["extracted"],0)

    def test_missing_close_and_invalid_trade(self):
        self.daily(0, ClsPric="")
        self.daily(1, TtlTradgVol="0")
        self.daily(2, HghPric="100")
        self.assertEqual(self.read()["extracted"],0)

    def test_chronology(self):
        self.daily(1)
        self.assertRaises(ValueError,self.read)
        self.daily(0)
        self.assertRaises(ValueError,self.read)

    def test_cli(self):
        for n in range(25):
            self.daily(n)
        def run():
            self.read()
            return subprocess.run([sys.executable, "-B", Path(__file__).with_name("review_bhavcopy.py"),
                                   self.path], capture_output=True, text=True)
        first = run()
        self.assertEqual(first.returncode,0,first.stderr)
        self.assertEqual(json.loads(first.stdout)["extracted"],25)
        self.assertEqual(run().stdout,first.stdout)
        self.spec["sessions"].pop()
        self.assertEqual(run().returncode,2)
