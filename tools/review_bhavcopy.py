"""Review a single issue against an independently supplied calendar and daily CM UDiFF files."""
import argparse
import csv
from datetime import date
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

COLUMNS = {"TradDt", "Sgmt", "Src", "ISIN", "TckrSymb", "SctySrs", "OpnPric", "HghPric",
           "LwPric", "ClsPric", "LastPric", "PrvsClsgPric", "TtlTradgVol"}
MAX_BYTES = 64 * 1024 * 1024


def require(ok, why):
    if not ok:
        raise ValueError(why)


def session(value):
    require(date.fromisoformat(value).isoformat() == value, "expected ISO session date")
    return value


def content(path, data):
    if path.suffix.lower() == ".csv":
        return path.name, data
    require(path.suffix.lower() == ".zip", "expected CSV or ZIP")
    with ZipFile(io.BytesIO(data)) as z:
        files = [item for item in z.infolist() if not item.is_dir()]
        require(len(files) == 1 and files[0].filename.lower().endswith(".csv"),
                "expected exactly one CSV in the ZIP")
        item = files[0]
        require(item.file_size <= MAX_BYTES and not item.flag_bits & 1, "large or encrypted member")
        return item.filename, z.read(item)


def number(raw):
    require(re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,12})?", raw), "invalid numeric field")
    return Decimal(raw)


def extract(payload, day, venue, symbol, isin):
    reader = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    headers = [name.strip() for name in next(reader, [])]
    require(len(headers) == len(set(headers)) and COLUMNS <= set(headers),
            "unsupported UDiFF header or duplicate field")
    hits = []
    for index, fields in enumerate(reader, 2):
        if not fields:
            continue
        require(len(fields) == len(headers), f"malformed record {index}")
        row = dict(zip(headers, (v.strip() for v in fields)))
        if row["ISIN"] == isin:
            hits.append((index, row))
    require(len(hits) == 1, f"expected one row for ISIN, found {len(hits)}")
    index, r = hits[0]
    require(r["TradDt"] == day and r["Src"] == venue and r["Sgmt"] == "CM",
            "wrong trading date, venue or segment")
    require(r["TckrSymb"] == symbol and r["SctySrs"], "review identity or missing series")
    op, high, low, close = (number(r[k]) for k in ("OpnPric","HghPric","LwPric","ClsPric"))
    require(0 < low <= min(op, close) and max(op, close) <= high, "invalid traded OHLC")
    volume = number(r["TtlTradgVol"])
    require(volume > 0 and volume == volume.to_integral_value(), "unconfirmed trade volume")
    last = number(r["LastPric"]) if r["LastPric"] else None
    previous = number(r["PrvsClsgPric"]) if r["PrvsClsgPric"] else None
    return dict(csv_record=index, series=r["SctySrs"], open=str(op), high=str(high),
                low=str(low), close=str(close), last_trade=None if last is None else str(last),
                last_differs=None if last is None else last != close,
                previous_close=None if previous is None else str(previous), volume=str(volume))


def review(manifest):
    raw = manifest.read_bytes()
    spec = json.loads(raw)
    venue, symbol, isin = (spec[k] for k in ("venue", "symbol", "isin"))
    require(venue in ("NSE", "BSE") and symbol.strip() and re.fullmatch(r"IN[A-Z0-9]{9}[0-9]", isin),
            "need venue, symbol and Indian ISIN")
    require(spec["calendar_ref"].strip(), "independent calendar reference required")
    days = [session(r["date"]) for r in spec["sessions"]]
    require(days and days == sorted(set(days)) and days[0] == session(spec["listing"]),
            "calendar must be unique, ascending and start at listing")
    root = manifest.resolve().parent
    records = []
    prior = None
    for entry in spec["sessions"]:
        record = dict(date=entry["date"], flags=[])
        records.append(record)
        try:
            require(entry.get("file") and entry.get("locator"), "missing report or locator")
            path = (root / entry["file"]).resolve()
            require(path.is_relative_to(root) and path.is_file(), "missing or out-of-scope report")
            require(path.stat().st_size <= MAX_BYTES, "oversize report")
            data = path.read_bytes()
            record.update(locator=entry["locator"], sha256=sha256(data).hexdigest())
            require(record["sha256"] == entry.get("sha256"), "missing or mismatched source digest")
            name, payload = content(path, data)
            record.update(member=name, csv_sha256=sha256(payload).hexdigest())
            record.update(extract(payload, entry["date"], venue, symbol, isin))
        except (OSError, ValueError, BadZipFile, csv.Error, RuntimeError, EOFError) as exc:
            record["flags"].append(str(exc))
            prior = None
            continue
        if prior is not None:
            if prior["series"] != record["series"]:
                record["flags"].append("review series change")
            if record["previous_close"] is None or Decimal(prior["close"]) != Decimal(record["previous_close"]):
                record["flags"].append("reconcile previous close and corporate actions")
        elif len(records) > 1:
            record["flags"].append("prior session unresolved")
        prior = record
    return dict(venue=venue, symbol=symbol, isin=isin, calendar_ref=spec["calendar_ref"],
                manifest_sha256=sha256(raw).hexdigest(), expected=len(days),
                extracted=sum("close" in r for r in records),
                flagged=sum(bool(r["flags"]) for r in records),
                sessions_missing_to_25=max(0,25-len(days)), certified=False, records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    report = review(args.manifest)
    print(json.dumps(report, indent=2))
    raise SystemExit(2 if report["flagged"] or report["sessions_missing_to_25"] else 0)
