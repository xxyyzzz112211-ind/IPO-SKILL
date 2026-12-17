# IPO Success Pattern Lab

The study design is recorded. The 20-IPO pilot awaits official source access. **No real IPO has been classified, no holdout selected and no model fitted.**

| File | Purpose |
| --- | --- |
| [Original v2.0.0 ZIP](releases/ipo-success-pattern-lab-v2.0.zip) | Original uploaded bytes, also preserved in commit 9945233 |
| [v2.1.0-dev.1 ZIP](releases/ipo-success-pattern-lab-v2.1.0-dev.1.zip) | Portable development build, based on the original |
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

The release checker compares the ZIP with the source tree, extracts into a new directory, runs 35 baseline tests and 28 new tests and checks five synthetic examples. For a new release, change VERSION and the release date in tools/package.py and run with --build. Do not overwrite a prior version. Keep the baseline archive unchanged.

## Resume the task

Use the latest verified journal for this study. The first start was 17 December 2026 at 17:24:08 IST. Confirm the last completed session for each venue at that instant before selecting any issues. All 13 original discovery requests received proxy 403 responses. After a network change, record a fresh audit under a new filename, or review authorized verified exports. Certify calendars, notices, prices, filings and the other evidence on the checklist. Neither an HTTP response nor a passing offline suite certifies an exchange.

The target is 200 Mainboard and 200 combined SME issues. The pilot draws 10 Mainboard, 5 NSE Emerge and 5 BSE SME from development dates only. Both 20% and 30% are tested on the same 25-session history. The latest 30% by board, including boundary-date ties, stays out of development.

The initial checkpoint was restored into a separate directory and verified against all three units. The checkpoint requires the code in release 2.1.0-dev.1. To test it without replacing live work, choose a new recovery directory.

```sh
python3 -B .agents/skills/ipo-success-pattern-lab/scripts/checkpoint.py recovered-study restore releases/ipo-study-P0-LOCK-20261217.zip fcdfadbd3c61296055188b7b65a6d1389009dd89eed69b94cb8500f7ad3c5d13
```

Only non-market setup artifacts are included here. Keep later journals, raw files, sealed rows, licensed data and private reviews in authorized storage with a separate backup. Check for a longer verified descendant before resuming from Git. Never commit credentials or private evidence. Auditor and Sentinel archives are absent, so their integration and regression suites remain untested.
