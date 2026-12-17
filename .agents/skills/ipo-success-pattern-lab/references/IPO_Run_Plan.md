# Running the Indian IPO study

**Recommendation for 17 December 2026** • Run the full study in Codex with a persistent local project folder, Python and verified access to exchange files. Use ChatGPT, Claude or Gemini to review individual filings, exceptions and the final report. Begin with a 20-IPO pilot, restore its checkpoint once, then expand to 400 eligible listings. Reserve about **50 GB** of working and backup space to start. Measure actual sizes during the pilot.

**Contents** • Setup and starter commands · model choice · sample size · disk and usage estimates · platform routes · references.

## Start in one project

1. Create a private local folder such as `C:\IPOStudy`. Put the portable ZIP there. Retain the original Auditor and Sentinel ZIPs beside it if you want the subsequent build to modify versions of those tools. The new package does not include those originals.
2. Open that folder as a local Codex project. Extract the ZIP so the project contains `.agents/skills/ipo-success-pattern-lab/SKILL.md`. The archive already contains its top-level folder. Alternatively, extract it normally and direct Codex to the SKILL.md file. Keep the same directory throughout. The ZIP includes a short project instruction for recognizing the resume phrase in a fresh chat. For a dedicated new project, copy the contents of assets/project-instructions.md to the project instructions or to an otherwise empty AGENTS.md. Preserve any existing project rules.
3. Give the first instruction below. Use the second only if you want to continue beyond the pilot. If you want to proceed automatically after a successful pilot, use the third instead of the first two.

**Pilot first**

> Use $ipo-success-pattern-lab in PILOT_ONLY mode. Read the bundled master prompt. Save ipo_study in this project. Check the sources and persistence, freeze the 200 Mainboard and 200 combined SME sampling rule and run the 20-IPO pilot. Prove a checkpoint restores correctly. Report actual coverage, storage, elapsed time, blockers and revised estimates. Keep the holdout sealed. Do not invent missing evidence.

**Expand from the pilot**

> Continue the verified pilot in STUDY mode. Preserve the same dates and frozen definitions. Expand to the full 400 eligible IPOs, counting pilot observations only once. Complete both thresholds, the out-of-time checks and the study report. Keep probabilities disabled wherever validation is inadequate.

**One instruction for a complete build and study**

> Use $ipo-success-pattern-lab in BUILD_AND_STUDY mode. Follow the bundled master prompt, use the original skill archives if available, save the study in this project and prove recovery during the pilot. Continue through the frozen 400-IPO study and package the verified outputs. Keep the original files unchanged and report missing evidence. Keep going across phases while tools and usage allow.

**After an interruption**

> Resume the task

After your usage becomes available, reopen that same thread and folder. In Codex CLI, `codex resume` can reopen a saved conversation. The instruction tells the skill to find its previous journal and verify the next unit. A task interrupted halfway through a batch may repeat that batch. Changing devices, using a fresh chat or losing access to local files can require the most recent checkpoint and its source store. Never rely on chat memory as the only backup. The phrase does not renew usage, authentication or storage.

## Model and effort

| Work | Recommended choice when offered | Practical reason |
|---|---|---|
| One default for the build | GPT-6.2 Sol, High | A practical balance for writing code, checking filings and handling multiple sources |
| Repetitive data work | GPT-6.2 Sol, Medium | Use deterministic Python for label arithmetic, file checks, extraction batches and repeatable tests |
| Difficult accounting, conflicting filings and sector classification | GPT-6.2 Sol, High or GPT-6.3 Astra, Medium | Allocate more analysis to deciding comparability and resolving exceptions |
| Independent final review | Extra High where available on the selected model, or GPT-6.3 Astra at the strongest available effort | Reserve for leakage, statistical assumptions and release decisions |

The model picker depends on plan, workspace and rollout. If Astra offers only Light and Medium, select Medium. Use the strongest available coding model at High for difficult work if these models are absent. It is unnecessary to use Extra High to repeat deterministic calculations. Use a separate implementation to audit numerical results. Never assume that changing the model gives independent data. No fixed usage-window count or completion time is defensible before measuring source access and extraction speed.

## How many companies?

| Work item | Size | Interpretation |
|---|---:|---|
| Candidate list | About 440 initially | Start at 220 per board for screening, extend only to enumerate the target |
| Pilot | 20 | 10 Mainboard, 5 NSE Emerge, 5 BSE SME. Reuse eligible cases. |
| Frozen study | 400 | 200 Mainboard and 200 SME **across** both SME platforms. Evaluate every listing at 20% and 30%. |
| Threshold records | 800 | Each company contributes two labels from the same path. One 30% winner is also a 20% winner. |
| Required daily records | 10,000 | 400 × 25 expected company-sessions. Through day 40 the maximum is 16,000. |
| Core financial reviews | 400 | Aim for all companies, including failures and cash flows. Flag unavailable documents or fields. |
| Additional forensic reviews | Up to 200 of those 400 | Per board, up to 25 BOTH, 25 ONLY20 and one distinct control per deep case. Sparse matching lowers this. |
| Nominal out-of-time test | About 60 per board | Dates move together, incomplete paths reduce usable n, and conditional retention has a smaller denominator. |

SEBI reports 109 Mainboard IPOs and 257 SME listings for FY 2025–26. At that single-year pace, the two samples would cover roughly 1.8 and 0.8 years respectively. This is a workload illustration. Determine actual dates from the eligible list. Report a common-date comparison as a sensitivity to the unequal time spans. The original 150–200 per board window means 300–400 unique companies overall. A fixed 200 per board avoids stopping as soon as enough winners appear.

### What if 400 is too small?

No historical win rate was computed for this package. The table shows planning assumptions for **one threshold on one board**. A sample of 200 is useful for discovery. It can still give imprecise estimates for rare successes, especially within one industry.

| Hypothetical sustained success rate | Expected successes among 200 | Expected successes in a 60-case test | Cases for 30 / 50 expected successes | Cases for 20 expected successes in a 30% test |
|---:|---:|---:|---:|---:|
| 5% | 10 | 3 | 600 / 1,000 | 1,334 |
| 10% | 20 | 6 | 300 / 500 | 667 |
| 15% | 30 | 9 | 200 / 334 | 445 |
| 20% | 40 | 12 | 150 / 250 | 334 |

Use ceiling(events desired / assumed rate) or ceiling(events desired / (held-out fraction × assumed rate)). These are expectations. They do not assure an event count, precise calibration or comparable regimes. For example, 20 successes among 200 imply a Wilson 95% interval of roughly 6.6%–14.9%. A smaller subgroup has even wider uncertainty. If the sample is inadequate, publish counts, comparisons and uncertainty. Design a separate expanded or prospective validation study without tuning on viewed results.

## Storage and usage budget

Approximate, in decimal GB. Count each unique PDF only once. The draft, RHP and final prospectus total 35.09 MB in one official example listed below. Use that one issuer only as a sizing example. Four hundred companies may require about 800 draft/RHP files and up to 400 final prospectuses, plus amendments, notices and index history, with fewer separate documents for some issues.

| Assumed retained source files per company | 400 companies | With 25% extra for text, tables, code and logs | Plus one full backup |
|---|---:|---:|---:|
| 15 MB | 6 GB | 7.5 GB | 15 GB |
| 35 MB | 14 GB | 17.5 GB | 35 GB |
| 60 MB | 24 GB | 30 GB | 60 GB |

Allow more for full exchange archives, OCR images, document revisions, multiple backups or scenario workbooks. Reserve about 50 GB initially and increase to 60 GB or more for large files. An independent backup on a second drive can take part of this budget. Check available space before large downloads. A small prompt or ZIP contains no filing archive. Bulk PDF uploads into an ordinary chat are a poor storage plan.

After the pilot, calculate source bytes, extracted bytes, pages and elapsed time separately by Mainboard, Emerge and BSE SME. Multiply the per-platform observed means by the frozen counts, add shared files once and reserve 25% contingency. Also show a high case from large observed files. Separate one-time setup, download time, OCR, human-review exceptions, model usage and retries. Extrapolate routine work only after observing a complete batch. At the default sizes there are about 18 universe batches, 28 price batches, 80 core batches and up to 100 deep batches, plus setup and analysis. These counts describe checkpoints. Chat messages and usage windows will vary.

## Platform routes

| Platform | How to use the package |
|---|---|
| Codex | Unpack the skill under the project's .agents/skills directory. Open the same local project on each return. Use the starter above. |
| ChatGPT | If your workspace offers Skills upload, use the skill ZIP through the available uploader. Otherwise attach the standalone master Markdown and ask it to follow PILOT_ONLY or EVALUATE. Provide the latest checkpoint in a new conversation when needed. |
| Claude | Upload the ZIP as a custom skill through Plugins or Customize → Skills, as available. In a project without skill support, add the master as instructions or a project file and refer to it by name. Verify code and file access first. |
| Gemini CLI | Unpack into .gemini/skills or the shared .agents/skills project directory. Use /skills reload and confirm the skill is listed. |
| Gemini web | Create a Gem, add the master prompt to Knowledge or paste the relevant text, then instruct it to follow the attached master for the requested mode. Extract the Markdown first if necessary. Use a code-capable environment for scripts. |

Use this short adapter in a web chat or Gem when the native skill picker is unavailable.

> Read IPO_Master_Prompt_v2.md as my study instructions. Start in PILOT_ONLY mode unless I give another mode. On “Resume the task”, load the saved state first. Tell me which files, code execution, source access and persistence you actually have. Do not report a download, calculation, test or model you could not verify.

The packaging and deterministic helpers were checked locally. A live import on every vendor, data-provider coverage, future quota availability and full empirical performance were not tested.

## Reference links

- [SEBI annual report for FY 2025–26, page 56](https://www.sebi.gov.in/reports-and-statistics/publications/aug-2026/SEBI%20ANNUAL%20REPORT%202025_26.pdf#page=56) and [NSE issuer filing sizes](https://www.nseindia.com/static/investor-relations/offer-documents)
- [OpenAI model and effort selection](https://learn.chatgpt.com/docs/models), [Codex skills](https://learn.chatgpt.com/docs/build-skills), [Codex CLI](https://learn.chatgpt.com/docs/codex/cli), [ChatGPT skill availability](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [usage limits](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits)
- [Claude custom skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude), [Gemini CLI skills](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/using-agent-skills.md) and [Gemini Gems](https://support.google.com/gemini/answer/15146780?hl=en)
