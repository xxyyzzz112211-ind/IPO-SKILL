# Execution guide

Use the selected project directory for state. Commands below assume the current folder is the unpacked skill. Replace `../ipo_study` with the chosen persistent location when needed. Use Python 3.10+ (`python` or `python3`). These helpers use only the standard library. They never contact a website. Run the following first.

```sh
python -B scripts/preflight.py --test --workdir ..
python -B scripts/outcomes.py assets/synthetic-prices.json ../synthetic-output.json
python -B scripts/financials.py metrics assets/synthetic-financials.json
python -B scripts/financials.py peers assets/synthetic-peers.json
python -B scripts/patterns.py assets/synthetic-flags.json
```

The preflight checks packaged files against their SHA-256 manifest, executes offline tests when requested and reports optional local tools and free disk. It cannot validate a provider, archival rights or durable storage. Use assets/column-contracts.json as a starting point for normalized tables. It describes columns, separate missingness and minimum keys.

Synthetic dates are arbitrary consecutive days. No real trading calendar, company, return or hypothesis is represented. The price example should return one BOTH and one ONLY20. The financial example deliberately has missing fields. The example peer list rejects the different industry. The tiny screen cannot establish a checklist. Keep all tests out of the study tree. Use a fresh output filename for subsequent label runs.

## Journal

For a dedicated project, use assets/project-instructions.md to route continuation requests. For an initial run only, use a new empty study directory. Keep one writer. Example unit names below assume the agent has created and reviewed the actual files first. Pass paths to commit relative to the study root. Always include the checked unit manifest and every record needed to reproduce it. Do not commit a dummy file merely to advance the pointer.

```sh
python -B scripts/checkpoint.py ../ipo_study init references/IPO_Master_Prompt_v2.md P0-SETUP
python -B scripts/checkpoint.py ../ipo_study status
python -B scripts/checkpoint.py ../ipo_study commit P0-SETUP P0-LOCK units/P0-SETUP.json units/capabilities.csv --check "Verified coverage log and restored persistence probe"
python -B scripts/checkpoint.py ../ipo_study commit P0-LOCK P1-MB-001 PREREGISTRATION.md units/P0-LOCK.json --check "Reviewed frozen plan, hashes and cutoffs"
python -B scripts/checkpoint.py ../ipo_study bundle ../phase0-unique.zip
```

The journal keeps the master hash and the next expected ID. P0 should include input archive hashes, run controls, software, the work plan and test outputs. Use a small per-unit manifest for facts absent from the journal itself, including issuer IDs, counts, dependencies, error status and the reviewed source. Use `DONE` as next ID only when final checks and delivery are complete. Hashing proves integrity against the saved state. Independent verification of the data and the review claim is still required.

On **Resume the task**, reopen the same folder. Run status before writing and read the journal's next ID. A changed or missing committed file is an error. Keep the damaged copy and recover from a valid backup. A file present without a committed entry may belong to an interrupted unit. Move it to a quarantine folder outside the verified tree, then regenerate it from source. Never skip a unit merely because a filename exists. Regenerate derived summary views from immutable files. Store the printed bundle SHA-256 separately. Restore a trusted bundle into a new empty folder after validating names, checksum and available space. Run status there, reread the plan and continue.

Bundle writes a full ZIP of committed files, including the master, state and progress. It excludes uncommitted files. For large studies journal a source inventory and permitted hashed extracts. Keep immutable full PDFs in a separate backed-up content-addressed store and verify the referenced hashes on restore. A thin checkpoint requires access to that store. Use incremental backup or keep only the required independent copies according to the user's retention plan. Do not sync a live write from two computers.

## Normalized price input

Use the exact JSON array shape in the synthetic prices file. All records in one batch use one as-of date. Each record has a unique offer ID after de-duplication, board Mainboard or SME, venue NSE or BSE, listing and as_of dates (YYYY-MM-DD), final issue_price, provenance, source, issue_source and calendar_source. Use actual file locators or URLs and an evidence manifest. Provenance options are official-exchange-listing-history, licensed-market-data, user-supplied-verified and synthetic-test-fixture. Keep synthetic runs separate.

Populate sessions from a verified exchange calendar starting on listing and ending at the earlier of the chosen horizon or last completed session. Confirm calendar_verified, actions_verified and open_verified only after review. A truncated input calendar can falsely produce PENDING. Never construct the calendar from stock trades alone. Verify each row has the same identity and venue as the enclosing record. Export ISO dates, raw OHLC, series and status trade or no_trade. Use decimal strings, especially for prices. Optional prev_close and volume may be omitted if unknown. Supply no_trade_ref for a confirmed idle session. Use factor_num and factor_den of 1 normally. Apply the cumulative share multiplier to all subsequent raw prices and supply action_ref at each change. Example, after a two-for-one split, use 2 and 1. A continuity_ref must point to a reviewed explanation of a discrepancy. Keep the complete source trail outside the price file.

The helper evaluates 25 sessions, the first three sensitivities, day-25 endpoint and full-open preservation. If verified sessions 26 and 40 are supplied, it also evaluates next-25 retention and the session 40 returns. Use an extended calendar and event checks through the longest horizon supplied. Missing OHLC or conflicting data can lead to NC. It reports separate venue and board rates **within provenance**. Flagged rows have no assumed success. For a combined rate, deduplicate IDs and recompute from compatible raw observations without mixing source labels. Never average rates. Calculate tradability, venue-specific bands and other supplemental fields separately from the verified extended paths under the master prompt.

## Financials and comparable companies

For metrics use three consecutive full fiscal years in ascending order in one reconciled scope, INR crore amounts except per-share items. Use a positive outflow magnitude for cash_capex. Use unrestricted excess cash as cash when computing net debt and ROCE. Inputs include revenue, ebitda, ebit, pat, eps, cfo, cash_capex, equity, assets, debt, cash, finance_cost, current_assets, current_liabilities, receivables, inventory, cogs, payables and purchases. Missing fields produce partial calculations. Ratios are decimal fractions, multiples or days. Before using them document lost comparability, accounting choices and line mapping. Use separate sector KPIs for the financial family. This utility implements a core subset. Implement remaining metrics only on applicable, reconciled inputs following section 5.

For peers supply subject, candidates, metric and an offset-aware cutoff. Check industry, model, segment, stage, scope, accounting, lease_policy, period_kind, unit and basis. Record a unique economic group ID, comparable scale >0, direct flag, period_end, available_at, source and ratios. Use matched FY observations with period ends within 92 days and scale within a factor of three. Reject the subject, group affiliates, future observations and mismatches. The tool assumes human-verified classifications, current period, IFRS/Ind AS adjustments and sector appropriateness. It cannot infer business models from a stock symbol.

## Pattern screen

Use only fully assessed development cases. Include every computable issue once per snapshot and document the NC and missing-data flow separately. Choose board Mainboard with platform MAIN or SME with venue NSE or BSE. Give stage prebook or final, split train and scope full. Dates available_at, cutoff, resolved_at and train_end require explicit time-zone offsets. Use the latest publication time among included predictors. Set train_end to the purged training limit. Provide threshold-compatible label20 and label30 and the same prespecified Boolean flags for every issue per stratum. Use null for unknown. Financial flags must use eligible peer-relative measures, never raw cross-industry cutoffs. Feed all planned strata together for a joint false-discovery adjustment.

The helper returns cells [met and event, met and no event, unmet and event, unmet and no event], Wilson intervals, lift, two-sided Fisher p and joint Benjamini–Hochberg q with Benjamini–Yekutieli sensitivity q_by. The candidate field is only a preliminary screen. Include any additional hypothesis families in the final multiplicity calculation. Implement block intervals, sector robustness, validation and model gates from sections 7–9 separately. No code here fetches filings, fits a predictive model, places orders or verifies third-party access.
