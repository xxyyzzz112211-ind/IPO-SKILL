"""Synthetic regression tests for the development build. No live data."""
import copy
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import checkpoint
from filings import compare
from outcomes import result
from selftest import example
from universe import PLATFORMS, freeze, pilot, publish, verify_files


def fixture(n=220):
    start = "2026-12-17T17:24:08+05:30"
    days = [(date(2025, 1, 1)+timedelta(i)).isoformat() for i in range(260)]
    venue = dict(sessions=days, complete=True, last_completed=days[-1], verified_for=start,
                 history_exhausted=False, issues_source="ref", calendar_source="ref", cutoff_source="ref")
    issues = []
    for j, board in enumerate(("Mainboard", "SME")):
        for i in range(n):
            ident = j*1000+i
            issues.append(dict(id=str(ident), issuer="Fixture "+str(ident), isin=f"IN{ident:010}",
                               board=board, venue="NSE" if i%2 else "BSE", listing=days[i],
                               kind="mixed", industry=str(i%7), source="ref"))
    return dict(first_start_ist=start, provenance="synthetic-test-fixture", sources={"ref": {}},
                platforms={k:copy.deepcopy(venue) for k in PLATFORMS.values()}, issues=issues)


class TestUniverse(unittest.TestCase):
    def test_counts_and_blinding(self):
        data = fixture()
        out = freeze(data)
        self.assertEqual((len(out["train"]), len(out["holdout"])), (280,120))
        selected = out["selection"]["pilot_ids"]
        rows = [r for r in out["train"] if r["id"] in selected]
        self.assertEqual(len(rows), 20)
        self.assertEqual(sum(r["board"]=="Mainboard" for r in rows),10)
        for platform in ("NSE_Emerge","BSE_SME"):
            self.assertEqual(sum(r["platform"]==platform for r in rows),5)
        self.assertFalse(set(selected) & {r["id"] for r in out["holdout"]})
        self.assertRaises(ValueError, pilot, out["holdout"])
        data["issues"].reverse()
        self.assertEqual(freeze(data),out)

    def test_dual_and_conflict(self):
        data = fixture()
        data["issues"].append(dict(data["issues"][40],venue="NSE"))
        row, = [r for r in freeze(data)["train"] if r["id"]=="40"]
        self.assertEqual(row["venue"],"NSE")
        self.assertEqual(set(row["venue_sources"]),{"NSE","BSE"})
        data["issues"][-1]["id"]="bad"
        self.assertRaises(ValueError,freeze,data)

    def test_duplicate(self):
        data = fixture()
        data["issues"].append(data["issues"][0])
        self.assertRaises(ValueError,freeze,data)

    def test_tie_at_boundary(self):
        data = fixture()
        data["issues"][159]["listing"]=data["issues"][160]["listing"]
        self.assertEqual(freeze(data)["selection"]["counts"]["Mainboard"]["test_n"],61)

    def test_maturity_and_exclusions(self):
        data = fixture()
        days = data["platforms"]["NSE_MAIN"]["sessions"]
        data["issues"][219]["listing"]=days[-24]
        data["issues"][217]["listing"]=days[-25]
        data["issues"][218]["kind"]="migration"
        out = freeze(data)
        self.assertEqual([r["id"] for r in out["pending"]],["219"])
        self.assertEqual(out["excluded"][0]["reason"],"migration")
        self.assertEqual(out["holdout"][0]["completed"],25)

    def test_venue_specific_calendar(self):
        data=fixture()
        data["platforms"]["BSE_MAIN"]["sessions"].pop(38)
        self.assertRaises(ValueError,freeze,data)

    def test_reject_labels_and_unverified_dates(self):
        data=fixture()
        data["issues"][0]["open"]=150
        self.assertRaises(ValueError,freeze,data)
        data=fixture()
        data["platforms"]["NSE_MAIN"]["last_completed"]="2026-12-18"
        self.assertRaises(ValueError,freeze,data)

    def test_short_history(self):
        data=fixture(30)
        self.assertRaises(ValueError,freeze,data)
        for venue in data["platforms"].values():
            venue["history_exhausted"]=True
        self.assertEqual(len(freeze(data)["train"]),42)

    def test_venue_gap(self):
        data=fixture()
        for row in data["issues"]:
            if row["board"]=="SME":
                row["venue"]="NSE"
        self.assertEqual(freeze(data)["selection"]["shortfalls"],{"BSE_SME":5})

    def test_fixture_export(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"input.json"
            path.write_text(json.dumps(fixture()))
            self.assertRaises(ValueError,publish,path,Path(d)/"output")
            self.assertFalse((Path(d)/"output").exists())

    def test_source_digest(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"a"
            src.write_bytes(b"fixture")
            sources={"ref":dict(reviewed=True,path="a",locator="test",sha256=hashlib.sha256(b"fixture").hexdigest())}
            verify_files(sources,Path(d))
            src.write_bytes(b"changed")
            self.assertRaises(ValueError,verify_files,sources,Path(d))


def filing():
    t="2024-05-01T12:00:00+05:30"
    rows=[dict(field=k,raw=v,unit="INR_cr",scope="group",period="FY23",verified=True,page_ref="p5")
          for k,v in (("assets","100.00"),("equity","60.00"),("liabilities","40.00"))]
    new=dict(doc_id="rhp",offer_id="fixture",published_at=t,available_at=t,source_ref="synthetic",facts=rows)
    old=copy.deepcopy(new)
    old["doc_id"]="draft"
    old["facts"][0].update(unit="INR_lakh",raw="9000")
    return dict(draft=old,filing=new,cutoff=t)


class TestFilings(unittest.TestCase):
    def test_conversion(self):
        r=compare(filing())
        self.assertEqual(r["delta"][0]["change"],10)
        self.assertEqual(r["checks"][0]["status"],"pass")
        self.assertEqual(r["checks"][1]["status"],"unavailable")

    def test_rounding(self):
        x=filing()
        x["filing"]["facts"][0]["raw"]="100.01"
        self.assertEqual(compare(x)["checks"][0]["status"],"pass")
        x["filing"]["facts"][0]["raw"]="100.02"
        self.assertEqual(compare(x)["checks"][0]["status"],"quarantine")

    def test_missing_draft(self):
        x=filing()
        x["draft"]=None
        self.assertEqual(compare(x)["delta"][0]["status"],"draft_unavailable")

    def test_new_period(self):
        x=filing()
        x["draft"]["facts"][0]["period"]="FY22"
        self.assertEqual([v["status"] for v in compare(x)["delta"][:2]],["absent_in_new","new_key"])

    def test_units(self):
        x=filing()
        x["filing"]["facts"][1]["unit"]="shares"
        self.assertRaises(ValueError,compare,x)

    def test_cutoff(self):
        x=filing()
        x["cutoff"]="2024-05-01T11:59:59+05:30"
        self.assertRaises(ValueError,compare,x)


class TestAdditionalChecks(unittest.TestCase):
    def test_zero_volume_and_currency(self):
        for change in (dict(volume=0),dict(currency="USD"),dict(venue="BSE"),dict(id="wrong")):
            x=example()
            x["rows"][3].update(change)
            self.assertEqual(result(x)["group"],"NC")

    def test_survival(self):
        x=example("140")
        x["rows"][4].update(close="125",low="125")
        r=result(x)
        self.assertEqual(r["group"],"ONLY20")
        self.assertEqual(r["first_breach_date30"],x["sessions"][4])
        self.assertTrue(r["survived30"]["1"])
        self.assertFalse(r["survived30"]["25"])
        self.assertTrue(r["survived20"]["25"])

    def test_interrupted_publish(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"study"
            src=Path(d)/"master"
            src.write_text("synthetic")
            checkpoint.init(root,src,"A")
            (root/"file").write_text("synthetic")
            with patch("checkpoint.os.replace", side_effect=OSError("interrupted")):
                self.assertRaises(OSError,checkpoint.commit,root,"A","B",["file"],"verify")
            self.assertEqual(checkpoint.verify(root)["next"],"A")
            checkpoint.commit(root,"A","B",["file"],"verify")
            for _ in range(2):
                self.assertRaises(ValueError,checkpoint.commit,root,"A","B",["file"],"verify")
                self.assertEqual(len(checkpoint.verify(root)["units"]),1)


class TestReleaseReview(unittest.TestCase):
    def setUp(self):
        import validation
        self.review=validation.review
        n=[(110,90),(60,50),(60,140),(80,120),(50,30),(50,150)]
        self.sample=dict(as_of="2026-01-01", training_end="2025-10-01", board="Mainboard",
                         platform="MAIN", stage="prebook", provenance="user-supplied-verified",
                         components={key:dict(positive=p,negative=q,skill_lower95=0.01,brier_skill=0.1,
                                              slope=1,slope_lower95=0.7,slope_upper95=1.3,intercept=0)
                                     for key,(p,q) in zip(validation.COMPONENTS,n)})
        for key in ("provenance_verified","integrity_verified","precision_justified","baselines_passed",
                    "subgroups_covered","direction_stable","time_purge_verified","nesting_verified"):
            self.sample[key]=True

    def test_no_automatic_promotion(self):
        r=self.review(self.sample)
        self.assertFalse(r["failures"])
        self.assertEqual(r["probability_basis"],"none")

    def test_insufficient_events(self):
        self.sample["components"]["hold30"]["positive"]=19
        self.assertEqual(self.review(self.sample)["status"],"withhold")

    def test_missing_joint(self):
        self.sample["components"].pop("joint20")
        self.assertEqual(self.review(self.sample)["status"],"withhold")

    def test_inconsistent_denominator(self):
        self.sample["components"]["hold20"]["negative"]=30
        self.assertEqual(self.review(self.sample)["status"],"withhold")

    def test_uncertain_calibration(self):
        self.sample["components"]["open20"]["slope_lower95"]=0.1
        self.assertEqual(self.review(self.sample)["status"],"withhold")

    def test_stale_or_synthetic(self):
        self.assertRaises(ValueError,self.review,dict(self.sample,as_of="2026-06-01"))
        self.assertRaises(ValueError,self.review,dict(self.sample,provenance="synthetic-test-fixture"))


class TestRestore(unittest.TestCase):
    def test_restore_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)
            m=base/"source"
            m.write_text("synthetic")
            root=base/"study"
            checkpoint.init(root,m,"A")
            archive=base/"bundle.zip"
            checkpoint.bundle(root,archive)
            copy=base/"recovered"
            self.assertRaises(ValueError,checkpoint.restore,archive,"wrong",copy)
            self.assertFalse(copy.exists())
            checkpoint.restore(archive,checkpoint.sha(archive),copy)
            self.assertEqual(checkpoint.verify(copy),checkpoint.verify(root))
            self.assertRaises(ValueError,checkpoint.restore,archive,checkpoint.sha(archive),copy)

    def test_concurrent(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"study"
            with checkpoint.single_writer(root), self.assertRaises(FileExistsError):
                with checkpoint.single_writer(root):
                    self.fail("concurrent admission")
            with checkpoint.single_writer(root):
                pass
