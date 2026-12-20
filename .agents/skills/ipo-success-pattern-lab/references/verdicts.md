# Mainboard retail decisions • 2.3.0

Use this route for Apply, Conditional Apply, Skip or Watchlist and listing-day gains. First complete the [filing and band review](mainboard.md). The engine reads dated data and a documented human assessment. It cannot obtain live prices, judge suitability or send orders. The package includes only fictitious examples. Historical and real issuer data belong in a separate private input.

```sh
python3 -B scripts/preflight.py --test
python3 -B scripts/verdicts.py assets/synthetic-verdicts.json ../example-decisions
```

Run from the extracted skill directory with Python 3.10+. Supply a new output path each time. Read decisions.md, decisions.csv, decisions.json and neighbors.csv. CSV gains are decimal returns. The band price and scenario prices are rupees. Attach the decision time, actual bid update, industry and peer rationale, downside per allotted lot and main invalidator. Preserve the individual offer screens separately from the historical study.

## Verdict rules

Start from a documented business assessment before looking at demand. Compare annual profit, operating cash and working capital over the longest genuinely comparable period. Check the interim period, debt, use of fresh funds, secondary sales, enlarged equity, material changes and promoter risks. Review post-issue earnings burden against individual comparable firms using contemporaneous quotes and aligned share bases. Explain sector trends and scale mismatches. Never treat a dated sector average as intrinsic value. Do not use a weighted score to manufacture precision.

| Decision | Meaning |
|---|---|
| Skip | A material valuation, business or cash concern rules out the offer, or the confirmation window closed. Strong bids cannot override an exclusion. |
| Watchlist | The thesis requires new evidence or the listing comparison is insufficient, inverted or has a nonpositive middle case. No application on this review. |
| Conditional Apply | Business review passed. Wait for all final-session conditions. If any is missing at the deadline, pass. |
| Apply | Every screen passed using fresh final-day evidence within the review window. This is a research opinion for a retail listing strategy. No automatic action follows. |

Use the standard gate for an acceptable operating thesis with manageable valuation and cash risks. Assign strict in advance for an otherwise eligible issue with material growth, valuation or earnings-quality dependence. Record why. Conditions are analyst-selected discipline, with no calibrated predictive meaning or legal status.

| Required minimum | QIB excluding anchors | NII | Retail | All categories |
|---|---:|---:|---:|---:|
| Standard | 5× | 2× | 1× | 3× |
| Strict | 10× | 2× | 1× | 5× |

Use consolidated exchange bid counts. Never add NII subcategories twice. On the scheduled closing day evaluate from 14:30 IST until the earliest of 16:00 IST, the exchange deadline or the user's earlier personal cutoff. The window is a research convention. Intermediaries may close earlier. Require bids, a market reading and news confirmation within that window and no older than 30 minutes. Nifty 50 must be down less than 1.5% on the day or higher, and India VIX below 20. Recheck on any price, size, timing or material news change. Do not rely on the earlier verdict after a change.

## Data for decisions

Start with the same as_of and issues format as mainboard.py. The complete example in assets/synthetic-verdicts.json is the field template. Use ISO timestamps with offsets. Add these entries.

1. Add screen with as_of, source URL, nifty four-week decimal return, vix level and history. The market context must already be public and at most 96 hours old. Use the latest completed session, recording any holiday substitutions. Update issuer sector returns on the same dates. A separate fresh intraday report is required for Apply.
2. For each issue supply policy with assessed_at, assessment (exclude, review, eligible), gate (standard or strict), reason, trigger, peer_note, sector_note, peer_source, sector_source, family and sector four-week decimal return. Include relevant price and earnings evidence. The engine applies the qualitative assessment supplied by the reviewer. It never assigns that evidence independently.
3. For the final session refresh the dated issue and demand inputs and save them as a new snapshot. Use nse_offer.py on the permitted latest reports. Reconcile all amounts. Refresh sources including publication and observation times. Remove already closed offers from the new pre-close run. Optional policy.personal_cutoff sets an earlier deadline. Add policy.fresh_market with at, source, nifty_day as a decimal daily return, and vix. After checking terms and material news, add reviewed_at and terms_and_news_clear inside policy. Leave them absent when unverified. Never mark a past review using later information.
4. Historical rows need a unique isin, name, venue NSE, board Mainboard, stage RHP, sample development, ISO week, listed and resolved dates, 25 sessions, verified source URL, issue and open, size in ₹ crore, primary fraction of gross proceeds, family, profile, market and sector four-week decimal returns and vix. Use profit/in, profit/out, loss/in or loss/out for positive versus nonpositive PAT and nonnegative versus negative cash. Add valuation, volume, demand, code20 and code30 for inspection. Include all eligible failures. Precheck platform, rule era, corporate actions, auction, resolved observations and leakage. Do not use a holdout or an unresolved name. For a different platform or interrupted data, withhold analogues. Leave history empty to show unavailable cases. No live data is distributed in the release.

## Opening scenarios

Use the upper band for pre-close illustrations. This method describes historical deals of similar scale and structure. It cannot establish a fair company price, an expected return weighted by probabilities or a guaranteed loss bound. Historical demand, trading volume and the later 25-close results are displayed for audit only. Never treat final bids as known in advance.

Match within earlier NSE operating-company IPOs. Use a four-week Nifty 50 change ending on the Friday at least seven calendar days before the past listing, rolling holidays back. The lag approximates a pre-listing market snapshot. For live reviews use the latest available close. Use the same sector definitions across snapshots. Financial firms need different accounting and remain outside this route.

Weak markets have a change ≤ −1%, flat markets are between −1% and +1%, and strong markets have a change ≥ +1%. Within each select the 12 nearest IPOs using the following absolute gaps, each capped at one. Give each selected deal equal weight. Break ties by ISIN.

| Gap | Weight |
|---|---:|
| Absolute log10 ratio of offer values | 30% |
| Primary proceeds fraction | 20% |
| Profit and cash sign profile differs | 15% |
| Industry family differs | 15% |
| Difference in sector excess return divided by 10 percentage points | 10% |
| VIX gap divided by ten points | 10% |

Use at least ten observations and four distinct snapshot dates. Bear is the weak-market 10th percentile of open / issue − 1. Fair is the flat-market median. Bull is the strong-market 90th percentile. Interpolate at (n−1) × quantile. Preserve negative and crossed values. Test nearest ten, up to twenty and a pooled twenty. Report group counts and shares opening below issue, and highlight sensitivity. Do not interpret tails as hard limits or market moves as causing listing gains. These small exploratory groups cannot supply calibrated probabilities or holdout error. Review observations at or above 90% against actual price discovery rules. A reference upper band alone establishes no executable price. Keep a separate gross 10% fall stress and the filing valuation analysis.

After listing, score opening and all first 25 official closes separately against both 1.20 and 1.30 times the final issue price using the original outcome rules. No opening scenario implies a sustained premium.
