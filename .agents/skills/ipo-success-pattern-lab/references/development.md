# Development release 2.1.0-dev.1

This release extends 2.0.0. It requires only standard-library Python 3.10+ and was tested on 3.12.14. Use the [master](IPO_Master_Prompt_v2.md) for sector routing (§4), evidence and time rules, formulas, sampling, validation and scope. Keep a standalone copy when working in a text-only host. A text attachment does not register a skill or provide a Python runtime. For project installation extract the single folder under .agents/skills. Other hosts need their own supported import process. No vendor import, exchange data, backtest or release approval is included.

## Source access

Run from this folder with a fresh output path in your study. The first command is offline. The second makes a single HTTPS read per configured discovery route and writes a timestamped CSV.

```sh
python3 -B scripts/preflight.py --test
python3 -B scripts/source_audit.py /path/to/study/units/routes-001.csv
```

Review access terms, archive coverage, original files and row-level checks separately. A reachable landing page does not establish historical coverage. Use public or licensed sources within their terms. Source approval is manual. Keep the evidence inventory, originals, row locators, hashes, review and applicable rights together. Failure to verify a venue blocks a combined freeze.

## Sampling input contract

Run `python3 -B scripts/universe.py /path/to/reviewed.json /path/to/new-freeze`. Supply a single JSON object. This utility consumes a reviewed projection, without labels, prices or future features. Normalize symbols, renames, aliases, ISIN changes, events, sectors and dual listings before this step. Retain the full [issue table](../assets/column-contracts.json) separately.

- `first_start_ist` is the exact ISO timestamp with +05:30 offset from the journal. Verify that it matches before signing the unit. `provenance` is official, licensed or verified-user. Do not combine sources with incompatible rights. Synthetic fixtures are rejected at export.
- `sources` maps each evidence ID to a relative local path in `path`, lowercase file `sha256`, a nonempty `locator` (URL and page or row) and `reviewed` true. Verify the underlying observation before attesting. The tool checks bytes and structure only.
- `platforms` maps NSE_MAIN, BSE_MAIN, NSE_Emerge and BSE_SME to records. Each contains three registered source IDs in issues_source, calendar_source and cutoff_source. Set verified_for to first_start_ist. Include a sorted unique ISO-date array sessions of all relevant completed equity sessions through last_completed, matched to actual listings and special sessions. Mark complete true only after a manual coverage audit through the cutoff, including all offers tied at the oldest candidate date. Set history_exhausted true only for a verified end of history.
- `issues` is an array with exactly id (stable canonical offer ID), issuer (canonical name), isin, board (Mainboard or SME), venue (NSE or BSE), listing (YYYY-MM-DD), kind, industry and source (registered ID). Use one row per venue. Map fresh, ofs and mixed for IPOs. Exclusion kinds are fpo, rights, non_equity, reit, invit, relisting, direct, migration and withdrawn. Exclusions can have null isin and listing. Unknown industries use an explicit unresolved stratum. A discrepancy between dual rows requires review.
- Output separates development, sealed identity rows and audit files. Move sealed rows to access-controlled storage under the study owner's control before development. Directory separation alone does not enforce access for a user with the same permissions. The pilot consumes training metadata only. It seeks industry breadth, then venue breadth and resolves ties by seeded SHA-256. Log gaps and use an earlier engineering sample if necessary. No market price is needed for selection.

For an in-memory synthetic demonstration, run from scripts. This fixture exercises the selector only. It never writes study output.

```sh
python3 -B -c 'from test_build import fixture; from universe import freeze; print(freeze(fixture())["selection"])'
```

## Filings and validation

Run `python3 -B scripts/filings.py assets/synthetic-filings.json`. The example documents the complete numeric input shape. Supply a verified numeric draft or null, a later filing and an offset-aware decision cutoff. Preserve a link to each original table via source_ref and page_ref. Use signed decimal strings including printed trailing zeros. Accepted units are INR, INR_lakh, INR_million, INR_cr, INR_per_share and shares. Monetary totals convert to crore. Changes compare the same field, scope and period. Relative change is a fraction for positive prior values only. A missing key alone cannot prove a deletion. Repeat for each amendment. Narrative changes and extraction still require page-level review.

For each disclosed equation in scripts/filings.py, sum half the final printed unit of every monetary term after conversion as the rounding tolerance. Share counts must tie exactly. Supply signed CFI, CFF, working-capital cash effects, FX and noncash adjustments, and positive tax expense, taxes paid and issue costs where applicable. Quarantine downstream ratios if a required check fails or lacks evidence. A passing subset does not set the reconciled flag for you.

Run `python3 -B scripts/validation.py diagnostics.json` for independent review of existing diagnostics. Use the TestReleaseReview sample in scripts/test_build.py for field names and types. It is a fabricated unit test. Each component requires integer positive/negative counts, skill_lower95, brier_skill, slope, slope_lower95, slope_upper95 and intercept. The reviewer must substantiate every attestation, including nesting on each forecast. The helper cannot fit or approve a model. It rejects stale, synthetic and future model inputs, checks event counts, population consistency, skill and calibration, and always returns probability_basis=none on valid inputs.

This build leaves archive acquisition, extraction, reconciliation review, analogues, modelling, independent replays and valuation decisions to subsequent work. Do not use a synthetic result in the study. See the [execution guide](execution.md) for other commands.

## Recovery

Use the checkpoint CLI with a single writer. An exclusive sibling .journal.lock serializes CLI operations. After a crash, check that no writer is active, inspect any abandoned lock and verify the last journal before continuing. Keep the bundle digest outside the archive. Restore only a trusted checkpoint, in a new directory with enough space.

```sh
python3 -B scripts/checkpoint.py /path/to/restored restore /path/to/bundle.zip EXPECTED_SHA256
python3 -B scripts/checkpoint.py /path/to/restored status
```

External raw files require their own backup. Keep the master and journal private when they contain sensitive material. Roll back the software by extracting the preserved v2.0.0 archive into a separate directory. Preserve newer studies and their exact code versions.
