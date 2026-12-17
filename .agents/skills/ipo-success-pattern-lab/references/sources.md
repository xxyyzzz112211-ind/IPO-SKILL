# Evidence register and integration notes

Research snapshot 17 December 2026. Reopen the source applicable to the issue's date. The links below support the design and serve as discovery routes. They do not verify a historical price path. Record the exact listing notice, attachment and archival file used for each issuer.

## Primary sources

| Evidence | What to check |
|---|---|
| [SEBI public issues](https://www.sebi.gov.in/filings/public-issues.html) and [book building](https://investor.sebi.gov.in/book_building.html) | Draft, RHP, final price and filing dates differ. Check addenda and the final filing. For SME use the actual exchange filing when appropriate. |
| [SEBI annual report 2025–26, page 56](https://www.sebi.gov.in/reports-and-statistics/publications/aug-2026/SEBI%20ANNUAL%20REPORT%202025_26.pdf#page=56) | Market-wide volumes as a scale check. The annual counts do not identify 25-day winners. |
| [NSE primary market](https://data.nseindia.com/primary-market), [public issues](https://www.nseindia.com/market-data/all-upcoming-issues-ipo) and [NSE reports](https://www.nseindia.com/all-reports) | Historical issue lists, official final CM-UDiFF bhavcopy, SME bhavcopy and dated reports. Confirm series transitions and file format by vintage. |
| [BSE](https://www.bseindia.com/) and [BSE SME](https://www.bsesme.com/) | Locate exchange notices, listing history, issue documents, official end-of-day reports, calendars, surveillance and actions independently. Direct BSE bhavcopy retrieval was not verified during packaging. Use verified licensed files or exchange exports when necessary. |
| [NSE special pre-open](https://www.nseindia.com/static/products-services/equity-market-special-pre-open-session) and [NSE special-session FAQ](https://nsearchives.nseindia.com/web/mediaattachment/2026-05/FAQ_Special_Pre-Open_Session_in_Capital_Market_Segment_Apr_2026_20260506130952.pdf) | Auction equilibrium, unsuccessful discovery, range controls, and opening price. Reconcile any fallback open with the applicable rule. |
| [NSE/IPO/68604](https://nsearchives.nseindia.com/content/circulars/IPO68604.pdf) and [NSE/CMTR/69388](https://nsearchives.nseindia.com/content/circulars/CMTR69388.pdf) | Check the 1 July 2025 bidding transition by issue opening date. Verify +90% and −20% special pre-open limits for applicable NSE Emerge listings from 4 August 2025. These do not set a bound for every later session. |
| [23 November SEBI notice](https://www.sebi.gov.in/media-and-notifications/press-releases/nov-2026/advisory-regarding-unregulated-pre-listing-premium-often-called-as-grey-market-premium-gmp-for-upcoming-initial-public-offers-ipos-_105942.html) and [16 December 2026 SEBI advisory](https://www.sebi.gov.in/sebi_data/attachdocs/dec-2026/1797420314167.pdf) | The November HTML displays 76/2026. The December advisory, paragraph 3, identifies the prior release as 75/2026. Preserve both locators. The later document addresses regulated entities and connected persons. The lab excludes unofficial premium inputs throughout as a research choice. |
| [NSE issuer documents](https://www.nseindia.com/static/investor-relations/offer-documents) | One example for storage. The DRHP, RHP and prospectus are shown at 10.59, 12.32 and 12.18 MB. Additional filings and supplements increase the total. |
| [UltraTech quarterly results](https://www.ultratechcement.com/corporate/media/press-releases/financial-results-q1fy27) and [Swiggy shareholder letter, page 8](https://www.swiggy.com/corporate/wp-content/uploads/2025/10/Covering-Letter_Letter-to-Shareholders_Signed.pdf#page=8) | Examples of cement capacity and per-tonne reporting versus quick-commerce basket, throughput and contribution economics. Use each dated source only when appropriate to its actual availability. |
| [Riley and coauthors on validation sample size](https://www.bmj.com/content/384/bmj-2023-074821.full) | General statistical rationale for a precision-based validation plan. This is a methods reference from clinical prediction. No IPO performance or cutoff is inferred from it. |

## Read-only connector policy

Try primary public files first. Use a documented bhavcopy provider where its exchange lineage is verified. Distinguish original files, licensed data, verified user files and unverified secondary extracts. Retain licensed status after successful spot checks. Archive accessible input, hash, timestamps and source switches. Never bypass an access restriction or depend on a name that was available in a past chat.

- `nse-bhavcopy`, if available, may supply NSE raw OHLCV, series, corporate actions and dated index data. Re-test date ranges, zeros and adjustment basis. Never assume it covers BSE.
- `cm-market`, when available, may supply timestamped current quotes and benchmark changes. Do not use as a historical universe or historical price source.
- Kite, if authorized, is restricted to market search, historical, quote, OHLC, LTP for context, help and session status. Do not use LTP for a daily close. No orders, GTT, alerts, portfolio, mutual funds, open_kite_view, logout, credentials or account changes. Prefer another source over an expired session. Verify adjusted versus raw prices. A symbol absent today may still belong in historical IPO data.
- Obtain final demand and allotment from official consolidated records. Use archived timestamps, filings and notices. No unsupported extrapolation from an intraday capture or later basis of allotment. Use paid sources only when authorized.
- Recheck a transient public read at most twice. Record source denial or entitlement failures. Do not keep retrying an authentication restriction. Missing one channel does not invalidate verified evidence elsewhere.

## Original package audit

The following historical audit is reproduced from v2.0.0. Its original inputs are absent from this development package. The earlier author reported inspecting three files. The following are the observed baselines in a local Python 3.12.16 environment with workbook dependencies available. They are independent of market data access.

| Input | Files | Observed status | SHA-256 of supplied file |
|---|---:|---|---|
| primary-issue-auditor_2.zip | 94 | 2.3.0, preflight ready, 337 tests passed | 1d033b41db108ff20c55d0061f980d63118468af366c5367c854916b8955b0e5 |
| primary-market-sentinel_2.zip | 76 | 4.3.0, preflight ready, 249 tests passed | eee5b97fe00028aa611c1e760331961f539f19212e650ade97af06ea5f33c231 |
| MASTER_PROMPT_IPO_Success_Study_v1.1.md | 1 | Original specification | 03e9c216f5e3511df77ce0762058f355b8d8d962bfa189a4bb2df5108afdd798 |

Among 64 same-path files, 31 are byte-identical. Eight identical scripts cover due diligence, evidence, mathematics, workbook, listing edge, listing tape, recalculation and run state. For an independent check, recompute from the source with separate logic. Two outputs using these same functions cannot be counted as independent votes.

Auditor has no production base-rate dataset in the supplied archive. Its v1 lookup requires board, size cohort and subscription band and its stale check uses 180 days. The directory discovery sorts filenames, so install an explicit resolver before using multiple source-specific files. A v1 opening distribution cannot provide 25-day rates. Its decision object permits additional metrics inside derived_metrics. Both implementations still require sentiment-related facts in phase 2B of run_state.py. The upgrade specification changes the actual workflow, validation and migration requirements, beyond editing a prompt line.

The existing Mainboard trigger uses boundaries 1, 2, 3, 5, 10, 15, 20, 30, 50, 100 and 150 times QIB, with a default 10, minimum boundary 3 and minimum sample 8. It also checks higher eligible boundaries and the closest eight issues. Retain the executable baseline when comparing. The original safeguards include Nifty 50 change at least −2% and no more than three of the latest ten same-board openings below issue. These are legacy filters, not regulatory rules. SME has no validated default split.

These source packages remain unchanged. The portable ZIP supplies an independent study workflow. A future upstream integration needs the original archives and its own migration and regression tests. No access to other project instructions, historical chats or installed package versions is assumed.
