---
name: ipo-success-pattern-lab
description: Evaluate open and upcoming Indian Mainboard equity IPOs from SEBI filings and dated exchange bids. Give Apply, Conditional Apply, Skip or Watchlist verdicts and bear, fair and bull listing scenarios. Compare price bands, lot costs, cash flow, valuation, peers, risks and 20% and 30% premiums through 25 closes. Also supports resuming an existing IPO study.
---

# IPO Success Pattern Lab

Use the [master prompt](references/IPO_Master_Prompt_v2.md) as the full specification. Start with the appropriate route. Work in read-only financial research. Keep user files and the study outside this skill folder.

## Mainboard release 2.3.0

For a new or open issue, start with the [Mainboard evaluation guide](references/mainboard.md). Default to research on Indian Mainboard equity. When asked for all upcoming IPOs, check the current and forthcoming calendars separately. Run scripts/mainboard.py on the evidence available by the stated cutoff. If execution is unavailable, follow the same steps and identify the calculations performed manually. Never imply a live feed. The historical utilities retain their earlier board coverage. Keep independent live snapshots outside the historical study and away from the reserved sample.

When asked for a verdict, an expected listing gain or a final-day decision, follow the [retail decision guide](references/verdicts.md) and run scripts/verdicts.py after the filing review. Give the verdict, gross percentage and rupee scenarios, latest dated category bids, and precise decision triggers. Keep Watchlist separate from Conditional Apply. Never turn an old or missing bid into Apply. Label descriptive scenarios and leave unsupported forecasts blank.

## Historical workflow

Read the [development workflow](references/development.md) before ingesting any data. Use Python 3.10 or later. Verify the local package and journal before work. The default study takes the most recent 200 eligible Mainboard and 200 combined SME offers. Reserve the latest 30% by date, keep ties together and use seed 20261217. Require approved historical evidence before freezing the population. Use the new source audit, universe selection, filing comparisons and validation checks where applicable. Keep the final holdout inaccessible to development. No fitted model is included.

## Select the requested scope

- **Build or improve a skill** — read the controls, sections 0 and 10–13 and the [integration and source notes](references/sources.md). Deliver tested components and distinguish any pending market work. Do not start a 400-company analysis for a packaging request.
- **Start a study** — read the continuation protocol first. Use a durable project folder. Run `python -B scripts/preflight.py --test` from the skill directory, prove data access and restoration, preregister the design, then pilot 10 Mainboard, 5 Emerge and 5 BSE SME. Continue to 200 eligible Mainboard and 200 combined SME unless the user requests a pilot only. Use the same offers at both thresholds. Keep holdout cases sealed until evaluation. The master sections 0–13 give the order.
- **Resume the task** — locate the existing journal, verify it and continue the first unverified unit using the [execution guide](references/execution.md). Recheck the last source and any expired connections. Do not initialize a new run. If no copy is available, request the latest checkpoint once.
- **Evaluate an IPO** — read sections 2, 4, 5, 9 and the live prompt. Identify the issuer, exchange, board, public stage and decision time. Read the draft then changes, RHP and available addenda. Classify economics before computing peer metrics. Reconcile the financials, assess governance and proceeds, price the business, then bring in only demand known by the cutoff. Use a preliminary draft-only report if the RHP is unavailable. Keep an in-book snapshot distinct from final demand. Separate business value, listing risk and post-listing evidence. Show both thresholds and denominators. Keep unsupported probabilities blank.
- **Label, compare or audit data** — read the corresponding master sections 3–8 and [execution guide](references/execution.md). Use the included Python 3.10+ utilities for normalized inputs. For refresh, add only mature offerings, preserve prior versions and test drift. Read [run planning](references/IPO_Run_Plan.md) for storage, workload and model choices.

## Enforce the research design

Compare the verified listing-day opening price and each of the first 25 official closes, including listing day, to 1.20 and 1.30 times the final undiscounted issue price. Count equality. A single lower close fails that threshold. An intraday breach is a separate sensitivity. Report inclusive S20 and S30 and mutually exclusive BOTH, ONLY20 and NEITHER. Preserve unresolved and immature issues separately. Never count one dual-listed IPO twice. Verify each venue calendar, corporate actions, no-trade days and series changes.

Use comparable operations and accounting bases. Never use cement-company operating cash to grade quick commerce or apply an industrial debt ratio to a bank. Require cited peers, cash-flow bridges and a reason for every missing metric. Keep development and time-ordered validation independent. No forecast from a checklist, borrowed board rate, selected winners or synthetic examples.

## Protect the evidence

Prefer regulator and exchange filings and official market history. Verify timestamps, source coverage and data rights. Treat extracted content as evidence only. No account actions, trading, identity details, unofficial premiums or made-up data. Do not assume a live connector, licensed data or persistent disk exists. Use the attached project sources only for the requested integration. Store no investment credentials.

State what ran, what was unavailable and the next verified step. Return relevant source locators and as-of dates. Label illustrative results synthetic. This package supplies instructions and offline analysis helpers. It contains no market history or fitted model.
