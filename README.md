# IPO Success Pattern Lab

[Download the Mainboard skill v2.3.0](releases/ipo-success-pattern-lab-mainboard-v2.3.0.zip) and read the [evaluation guide](.agents/skills/ipo-success-pattern-lab/references/mainboard.md). The [retail decision guide](.agents/skills/ipo-success-pattern-lab/references/verdicts.md) covers Apply, Conditional Apply, Skip and Watchlist. The skill checks closing-day demand and market conditions and illustrates bear, fair and bull opening gains using comparable historical offerings. The public package contains synthetic inputs only. Private research is kept separately. The historical source audit remains open and there is no fitted forecast model.

## Evaluate an issue

From the extracted skill directory, run the example with Python 3.10 or newer.

```sh
python3 -B scripts/preflight.py --test
python3 -B scripts/mainboard.py assets/synthetic-mainboard.json ../sample-review
python3 -B scripts/verdicts.py assets/synthetic-verdicts.json ../sample-decisions
```

For a decision, supply a dated assessment, verified exchange bids, market evidence and eligible historical data. The verdict script writes a decision memo, CSV, JSON and a list of matched offers. The example is fictional.

For a real review, verify filings and exchange terms, replace the synthetic input with the reviewed case and choose a fresh output directory. The CLI writes a Markdown memo, CSV scenarios and a JSON evidence record. Saved NSE responses can be normalized with scripts/nse_offer.py. There is no automated connection to a personal account.

## Archive

| File | Purpose |
| --- | --- |
| [Original v2.0.0 ZIP](releases/ipo-success-pattern-lab-v2.0.zip) | Original uploaded bytes, also preserved in commit 9945233 |
| [v2.1.0-dev.1 ZIP](releases/ipo-success-pattern-lab-v2.1.0-dev.1.zip) | Portable development build, based on the original |
| [v2.2.0 ZIP](releases/ipo-success-pattern-lab-mainboard-v2.2.0.zip) | Mainboard filing reviews and band calculations |
| [Project skill](.agents/skills/ipo-success-pattern-lab/SKILL.md) | Active source, with [development commands and input contracts](.agents/skills/ipo-success-pattern-lab/references/development.md) |
| [Master](ipo_study/MASTER_PROMPT.md) and [run plan](.agents/skills/ipo-success-pattern-lab/references/IPO_Run_Plan.md) | Original standalone text documents |
| [Preregistration](ipo_study/PREREGISTRATION.md) and [controls](ipo_study/design.json) | Sampling, blinding, discovery and release rules |
| [Progress](ipo_study/PROGRESS.md) and [source checklist](ipo_study/units/P0-source-checklist.md) | Verified units and next steps |
| [Design checkpoint](releases/ipo-study-P0-LOCK-20261217.zip) and [hashes](releases/SHA256SUMS) | Restorable pre-market journal. Keep the matching development ZIP with it. |

## Verify locally

Use Python 3.10+ from the checkout root. Only the standard library is required.

```sh
sha256sum -c releases/SHA256SUMS
python3 -B tools/package.py
python3 -B .agents/skills/ipo-success-pattern-lab/scripts/checkpoint.py ipo_study status
```

The release checker compares the ZIP with the source tree, extracts into a new directory, runs 96 tests, checks eight synthetic CLI examples and restores a synthetic checkpoint. For a new release, change VERSION and the release date in tools/package.py and run with --build. Do not overwrite a prior version. Keep the baseline archive unchanged.

## Resume the task

Use the latest verified journal for this study. The first start was 17 December 2026 at 17:24:08 IST. Confirm the last completed session for each venue at that instant before selecting any issues. All 13 original discovery requests received proxy 403 responses. After a network change, record a fresh audit under a new filename, or review authorized verified exports. Certify calendars, notices, prices, filings and the other evidence on the checklist. Exchange certification also requires manual coverage and licensing review.

The target is 200 Mainboard and 200 combined SME issues. The pilot draws 10 Mainboard, 5 NSE Emerge and 5 BSE SME from development dates only. Both 20% and 30% are tested on the same 25-session history. The latest 30% by board, including boundary-date ties, stays out of development.

The initial checkpoint was restored into a separate directory and verified against all three units. The checkpoint requires the code in release 2.1.0-dev.1. To test it without replacing live work, choose a new recovery directory.

```sh
python3 -B .agents/skills/ipo-success-pattern-lab/scripts/checkpoint.py recovered-study restore releases/ipo-study-P0-LOCK-20261217.zip fcdfadbd3c61296055188b7b65a6d1389009dd89eed69b94cb8500f7ad3c5d13
```

Only non-market setup artifacts are included here. Keep later journals, raw files, sealed rows, licensed data and private reviews in authorized storage with a separate backup. Check for a longer verified descendant before resuming from Git. Never commit credentials or private evidence. Auditor and Sentinel archives are absent, so their integration and regression suites remain untested.

## Source review before the pilot

The separate [daily report checker](tools/review_bhavcopy.py) reads locally authorized CM UDiFF files. It is an engineering aid for P0-SOURCES, outside the pinned skill. Only synthetic fixtures have been tested. Confirm actual exchange columns and conventions by reporting date before relying on it. The checker cannot certify calendars, coverage, price adjustments, trading rules, provenance or rights.

Use a private folder with one JSON manifest per issue. Derive the session list from a separately verified venue calendar, including holidays and special sessions. Include one entry per expected date, starting with the listing date. Keep a date-only entry for a missing report. Do not remove a missing date. This abbreviated example uses fictional identifiers and a placeholder digest.

```json
{
  "venue": "NSE",
  "symbol": "FIXTURE",
  "isin": "IN0000000000",
  "listing": "2025-01-01",
  "calendar_ref": "synthetic calendar reference",
  "sessions": [
    {"date": "2025-01-01", "file": "day1.zip", "sha256": "replace with reviewed file SHA-256", "locator": "exchange report URL or export ID"},
    {"date": "2025-01-02"}
  ]
}
```

Run from the repository root. Only run the second command with a real local manifest.

```sh
python3 -B -m unittest discover -s tools
python3 -B tools/review_bhavcopy.py ipo_study/raw/issue/manifest.json
```

Use CSV or a ZIP with one CSV under the manifest directory. The checker expects NSE or BSE in Src, CM in Sgmt and ISO dates in TradDt. It checks the recorded file hash, looks for one matching ISIN row per session and keeps ClsPric separate from LastPric. Review row numbers, missing data, changes in series, and previous-close breaks against the original files and action notices. An unsupported format or changed identifier requires manual reconciliation. Exit 2 indicates flagged rows or fewer than 25 listed dates. Exit 0 only confirms these structural checks. The tool emits no labels and never advances the journal. Keep reports and raw inputs out of Git.
