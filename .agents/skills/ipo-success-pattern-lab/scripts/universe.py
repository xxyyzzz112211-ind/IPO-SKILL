"""Freeze issue identities, chronological splits and a blinded development pilot."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from checkpoint import sha
from outcomes import iso, require

SEED = 20261217
BOARDS = ("Mainboard", "SME")
PLATFORMS = {("Mainboard", "NSE"): "NSE_MAIN", ("Mainboard", "BSE"): "BSE_MAIN",
             ("SME", "NSE"): "NSE_Emerge", ("SME", "BSE"): "BSE_SME"}
PILOT = {"Mainboard": 10, "NSE_Emerge": 5, "BSE_SME": 5}
IPO = {"fresh", "ofs", "mixed"}
EXCLUDED = {"fpo", "rights", "non_equity", "reit", "invit", "relisting",
            "direct", "migration", "withdrawn"}
FIELDS = {"id", "issuer", "isin", "board", "venue", "listing", "kind", "industry", "source"}
IST = timezone(timedelta(hours=5, minutes=30))


def verify_files(sources, base):
    """Verify local reviewed inputs. Never fetch or interpret source content."""
    for key, src in sources.items():
        require(key and src["reviewed"] is True and src["locator"].strip(), "unreviewed source")
        path = (base / src["path"]).resolve()
        require(path.is_relative_to(base.resolve()) and path.is_file() and path.stat().st_size
                and sha(path) == src["sha256"], "source file mismatch: " + key)


def calendars(data):
    start = datetime.fromisoformat(data["first_start_ist"])
    require(start.utcoffset() == IST.utcoffset(None), "need frozen IST start")
    require(set(data["platforms"]) == set(PLATFORMS.values()), "incomplete platform coverage")
    for name, entry in data["platforms"].items():
        for field in ("issues_source", "calendar_source", "cutoff_source"):
            require(entry[field] in data["sources"], "missing source for " + name)
        dates = [iso(d) for d in entry["sessions"]]
        require(entry["complete"] is True and dates and dates == sorted(set(dates))
                and dates[-1] == entry["last_completed"] <= start.date().isoformat()
                and entry["verified_for"] == data["first_start_ist"], "unverified calendar or cutoff")
        require(type(entry["history_exhausted"]) is bool, "state whether earlier issues exist")


def canonical(rows, sources):
    grouped, identities = defaultdict(dict), {}
    for r in rows:
        require(set(r) == FIELDS, "use the blinded identity projection only")
        require(all(isinstance(r[k], str) and r[k] and r[k].strip() == r[k]
                    for k in FIELDS - {"isin", "listing"}), "missing identity field")
        require(r["source"] in sources and (r["board"], r["venue"]) in PLATFORMS, "unverified issue")
        require(r["kind"] in IPO | EXCLUDED, "unmapped issue kind")
        if r["kind"] in IPO:
            iso(r["listing"])
            require(isinstance(r["isin"], str) and re.fullmatch(r"IN[A-Z0-9]{9}[0-9]", r["isin"]),
                    "unresolved ISIN")
            for token in (("isin", r["isin"]), ("event", r["issuer"].casefold(), r["listing"])):
                require(identities.setdefault(token, r["id"]) == r["id"], "conflicting offer IDs")
        pair = grouped[r["id"]]
        require(r["venue"] not in pair, "duplicate venue row")
        if pair:
            other = next(iter(pair.values()))
            require(r["board"] == "Mainboard" and all(r[k] == other[k] for k in FIELDS - {"venue","source"}),
                    "conflicting dual listing")
        pair[r["venue"]] = r
    for key in sorted(grouped):
        pair = grouped[key]
        chosen = pair.get("NSE") or pair["BSE"]
        yield dict(chosen, venue_sources={v: pair[v]["source"] for v in sorted(pair)})


def pilot(rows):
    """Round-robin across industries, then venues within industry using a seeded order."""
    require(all(r["split"] == "train" for r in rows), "holdout in selection input")
    chosen, gaps = [], {}
    def key(r):
        return hashlib.sha256(f'{SEED}:{r["id"]}'.encode()).hexdigest()
    for group, n in PILOT.items():
        pool = [r for r in rows if (r["board"] if r["board"] == "Mainboard" else r["platform"]) == group]
        industries, venues = Counter(), Counter()
        for _ in range(min(n, len(pool))):
            best = min(pool, key=lambda r: (industries[r["industry"]], venues[r["venue"]], key(r)))
            industries[best["industry"]] += 1
            venues[best["venue"]] += 1
            chosen.append(best["id"])
            pool.remove(best)
        if sum(industries.values()) < n:
            gaps[group] = n - sum(industries.values())
    return chosen, gaps


def freeze(data):
    require(data["provenance"] in {"official", "verified-user", "licensed", "synthetic-test-fixture"},
            "unknown provenance")
    calendars(data)
    eligible, screened = defaultdict(list), Counter()
    pending, excluded, train, holdout, counts = [], [], [], [], {}
    for r in canonical(data["issues"], data["sources"]):
        board = r["board"]
        screened[board] += 1
        if r["kind"] in EXCLUDED:
            excluded.append(dict(r, reason=r["kind"]))
            continue
        platform = PLATFORMS[board, r["venue"]]
        days = data["platforms"][platform]["sessions"]
        pos = bisect_left(days, r["listing"])
        require(pos < len(days) and days[pos] == r["listing"], "listing absent from venue calendar")
        r.update(platform=platform, completed=len(days)-pos)
        if r["completed"] < 25:
            pending.append(r)
        else:
            eligible[board].append(r)
    for board in BOARDS:
        exhausted = all(data["platforms"][p]["history_exhausted"]
                        for (b,v),p in PLATFORMS.items() if b == board)
        require(exhausted or (screened[board] >= 220 and len(eligible[board]) >= 200),
                "extend candidate history: " + board)
        ordered = sorted(eligible[board], key=lambda r: r["id"])
        ordered.sort(key=lambda r: r["listing"], reverse=True)
        cohort = ordered[:200]
        require(cohort, "no mature cases: " + board)
        boundary = cohort[(3*len(cohort)+9)//10 - 1]["listing"]
        for r in cohort:
            if r["listing"] >= boundary:
                holdout.append(dict(r, split="holdout"))
            else:
                train.append(dict(r, split="train"))
        counts[board] = dict(screened=screened[board], frozen=len(cohort), newest=cohort[0]["listing"],
                             oldest=cohort[-1]["listing"], test_from=boundary,
                             test_n=sum(r["listing"] >= boundary for r in cohort),
                             mature_outside=len(ordered)-len(cohort))
    selected, gaps = pilot(train)
    overlap = [max(c["oldest"] for c in counts.values()), min(c["newest"] for c in counts.values())]
    return dict(train=train, holdout=holdout, pending=pending, excluded=excluded,
                selection=dict(pilot_ids=selected, shortfalls=gaps, counts=counts, seed=SEED,
                               common_dates=overlap if overlap[0] <= overlap[1] else None))


def publish(path, dest):
    require(not dest.exists(), "use a new output directory")
    raw = path.read_bytes()
    data = json.loads(raw)
    require(data["provenance"] != "synthetic-test-fixture", "research export rejects fixtures")
    verify_files(data["sources"], path.parent)
    result = freeze(data)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)
        for name, value in result.items():
            target = stage / ("sealed" if name == "holdout" else "development" if name == "train" else "audit")
            target.mkdir(exist_ok=True, mode=0o700)
            payload = dict(provenance=data["provenance"], first_start_ist=data["first_start_ist"],
                           input_sha256=hashlib.sha256(raw).hexdigest(), **{name: value})
            (target / (name+".json")).write_text(json.dumps(payload, indent=2)+"\n", encoding="utf-8")
        stage.rename(dest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    publish(args.input, args.destination)
