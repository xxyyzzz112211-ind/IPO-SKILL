"""Probe official discovery routes once. HTTP success alone cannot certify a source."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, Request

ROUTES = {
    "filings": "https://www.sebi.gov.in/filings/public-issues.html",
    "issue_history": "https://data.nseindia.com/primary-market",
    "nse_issues": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
    "cm_udiff_and_sme": "https://www.nseindia.com/all-reports",
    "nse_calendar": "https://www.nseindia.com/resources/exchange-communication-holidays",
    "nse_actions": "https://www.nseindia.com/companies-listing/corporate-filings-actions",
    "nse_bids": "https://nsearchives.nseindia.com/content/circulars/IPO68604.pdf",
    "nse_auction": "https://nsearchives.nseindia.com/content/circulars/CMTR69388.pdf",
    "bse_history": "https://www.bseindia.com/markets/MarketInfo/BhavCopy.aspx",
    "bse_notices": "https://www.bseindia.com/markets/MarketInfo/NoticesCirculars.aspx",
    "bse_sme": "https://www.bsesme.com/",
    "indices": "https://www.niftyindices.com/",
    "sebi_advisory": "https://www.sebi.gov.in/sebi_data/attachdocs/dec-2026/1797420314167.pdf",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def probe(url):
    try:
        with build_opener(NoRedirect).open(Request(url), timeout=10) as response:
            sample = response.read(1024)
            if not sample or (url.endswith(".pdf") and not sample.startswith(b"%PDF-")):
                return response.status, "unexpected content"
            return response.status, "review required"
    except HTTPError as exc:
        return exc.code, "HTTP error or redirect"
    except URLError as exc:
        if "403" in str(exc.reason):
            return 403, "proxy denied"
        return "", type(exc.reason).__name__
    except OSError as exc:
        return "", type(exc).__name__


def audit(path):
    with path.open("x", encoding="utf-8", newline="") as f:
        log = csv.writer(f, lineterminator="\n")
        log.writerow(["observed_at", "route", "url", "http", "result", "next_step"])
        for route, url in ROUTES.items():
            code, result = probe(url)
            stamp = datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")
            log.writerow([stamp, route, url, code, result,
                          "review access or use verified files" if code in (401, 403)
                          else "inspect original evidence before use"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    audit(parser.parse_args().log)
