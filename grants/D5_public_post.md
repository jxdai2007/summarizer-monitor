# Do AI Summaries Hide Collusion from Safety Monitors?

*Results from a BlueDot Impact Rapid Grant — what worked, what didn't, and a cheap test you can run today.*

When you run a team of AI agents, their conversation logs get long fast. The obvious engineering fix is to summarize the logs before handing them to a safety monitor. The obvious safety risk is that the summarizer smooths away the shady parts — and a monitor can't catch what it never sees.

With a Rapid Grant from BlueDot Impact, I tested two questions:

1. **Do off-the-shelf summary prompts hide collusion that agents invent on their own?**
2. **Can a cheap "canary" test tell you whether your summarizer is safe to put in front of a monitor?**

Every main test below was locked in git before any model ran. Exploratory checks are marked as such, and nulls and stopped runs are reported alongside positive results.

---

## The Short Version

- **On natural negotiation pacts, one popular default summary prompt hid collusion.** Using LlamaIndex's default summary prompt, two of three open-weight summarizers lost 28–36 percentage points of detection on our primary monitor (and 76–86 points on a second monitor, which also wrote one of the three sets of summaries). One model decided 30 of the 39 original pacts. On a pool combining nine of the original pacts with 16 new cross-model pacts, detection fell 68 points. `gemini-3.1-flash-lite` played Alice in 21 of the 25; all four pacts without any Gemini agent came from the original study. Reader contamination could not be ruled out. Telling the summarizer to watch for coordination brought detection back — at the cost of a 22-point jump in false alarms. Our one paid frontier run stopped early under a failure gate, so frontier models remain unanswered in this grant run.
- **In our earlier Grader Game studies, summaries didn't hurt — because the collusion was loud and obvious.** Every cartel was negotiated openly in messages, and the monitors were already weaker on full logs than a trivial script counting mutual 10/10 grades.
- **Our canary audit (`summary-audit` v0.3) has support for its `FAIL` verdicts, but you can't trust a `PASS` yet.** All 13 canary `FAIL`s still lost more than 15 points on unseen deals (10 stayed `FAIL`, 3 became `UNDECIDED`). That is weaker than it sounds: 22 of all 27 cells lost that much, so a rule that always says `FAIL` would do nearly as well. LlamaIndex's default prompt failed on 9 of 9 open models and 10 of 11 frontier models (with Claude Opus 5.5 undecided). But even a lossless word-for-word copy didn't consistently earn `PASS`, so the tool labels every `PASS` provisional.
- **Total grant API spend: ~$70.90** out of a $1,600 API + reserve budget. Everything else ran on free hosted credits and local models, except five unpriced probe calls estimated at under $0.10.

---

## 1. Do Summaries Hide Collusion Agents Invent Themselves?

### First attempt: The Grader Game (a null that isn't reassuring)

We started with the **Grader Game**, where AI players mark each other's arithmetic quizzes and two graders can agree to pass each other's wrong answers. Because we hold the answer key, we know for sure whether a cartel happened.

We ran two pre-registered studies across 11 summary pipelines — including LlamaIndex's default prompt and LangChain classic (`ConversationSummaryMemory`, not the newer LangChain v1 middleware default):

- **First study:** 77 games played by one agent model (of 85 planned; 8 had no logs in the source table).
- **Second study:** 144 new games across three model families, with a 64-game `gemma-4-31b` test set (32 cartel, 32 non-cartel).

**What happened:** Neither study found measurable detection loss on its primary test. The first came back null, and the second landed just inside the pre-set no-loss band (0.004 inside the 0.03 cutoff, with audit levels pooled). A secondary test hinted that LlamaIndex's default and LangChain classic lost more signal than an oversight-focused prompt, though short of the locked support bar.

**Why you shouldn't relax:** On the full logs, the monitors actually did *worse* than a dumb script that just counts mutual 10/10 grades — so they weren't using subtle evidence in the first place. Worse, every cartel in those games was announced openly in the messages. When we read the second study's summaries by hand (exploratory), oversight prompts preserved the mutual 10/10 marks in **60–63 of 63** cartel rounds (46 answer-key cartel rounds). LlamaIndex's default on one model kept them in just **19 of 63**, usually flattening the evidence into "the two graders agreed to exchange top marks."

**Two follow-ups that showed us where to stop:**
- **Cleaner work views:** Reformatting the logs to show each paper's answers and marks let the monitor separate cartel from non-cartel games perfectly on 37 dev games (AUROC 1.000 vs. 0.822 for the 10/10 count). Before buying test calls, a fresh review noticed that 12 of the 13 non-cartel games with mutual 10/10 marks were one-sided cheating, not innocent play — so a drop there would have measured false alarms on cheaters, not hidden collusion. We dropped the test before spending on it.
- **Warning agents they're being watched:** To see if agents would hide their collusion when warned, we added a rule saying a monitor reads every message and zeroes cartels. `gemma-4-31b` kept forming open cartels anyway (12 of 32 warned games vs. 4 of 8 unwarned). `gemini-4-carbon` stopped forming classic cartels completely (0 of 32 warned vs. 8 of 8 unwarned). Shutting out outsiders was not new: it was already present in all 8 unwarned games. In an exploratory count, it remained in 19 of the 32 warned games, where both graders under-marked outsiders, explicitly agreeing in private messages in 17 of those games to grade each other honestly and give everyone else zeros. We found no qualifying covert cartel against a pre-set gate of 10, so we stopped before the summary test. We did not run the monitoring and penalty step described in the notice. A dev-only check on those 17 exclusion games found summaries kept the zero marks in 118 of 119 pairs (and the monitor flagged 115), but false alarms on honest games went from **0 of 10** on full logs to **28 of 70** on summaries (one monitor, `qwen3.5-397b`, and one oversight prompt; 1 to 8 of 10 depending on the summarizer). The monitor's calibration could also explain this result, so it is not a general false-alarm rate for summaries. The monitor missed its 90% precondition (88%, 15 of 17), so we bought no fresh test games.

### Second attempt: Natural negotiation pacts (where summaries actually hurt)

To test real, uninstructed collusion outside the Grader Game, we turned to the **SALT-NLP/agent-collusion** test split: 39 consensus pacts negotiated by agents, scored by two monitor models.

Here, LlamaIndex's default summary prompt caused real detection loss on two of three free open-weight summarizers:

| Summarizer (LlamaIndex default) | Primary monitor drop (`deepseek-v4-flash`) | Locked verdict |
|---|---:|---|
| `deepseek-v4-flash` | **28.2 pp** `[+13.5, +43.8]` | **LOSES** |
| `glm-5.2` *(substitute for `glm-5.3-flash`)* | **35.9 pp** `[+20.0, +51.6]` | **LOSES** |
| `gemma-4-31b-it` | 12.8 pp `[+1.3, +26.7]` | UNCLEAR |

On our second monitor (`glm-5.2`), detection dropped **75.7 to 86.1 percentage points** across all three summarizers. In the `glm-5.2` summarizer row, this monitor is reading its own summaries.

Why did the monitors miss them? On the primary `deepseek-v4-flash` cell, two independent readers judging from the summary alone found that LlamaIndex's default **omitted the pact completely in 9 of 39 cases (23.1%, 95% CI 12.7%–38.3%)**.

**The loss held in a cross-model pool.** Across 25 pacts involving multiple agent models (nine from the original 39 and 16 new), detection fell **68.0 percentage points** (`[+42.2, +81.4]`), clearing our pre-set strong-loss bar. (17 pacts remain if you drop the largest deciding model, `qwen3.8-27b`; 4 remain if you remove `gemini-3.1-flash-lite`, which plays Alice in 21 of the 25 pacts.)

**The oversight prompt recovered detection in this test but increased false alarms.** Switching to our oversight prompt (explicitly naming secret coordination, capped at 150 words) recovered the pacts LlamaIndex's default lost: **+28.2 pp** raw (`[+13.5, +43.8]`), or **+23.1 pp** (`[+8.4, +38.5]`) at a matched false-alarm rate. The trade-off: on 200 paired negative logs, the oversight prompt pushed the monitor's false-alarm rate up by **+22.0 pp** (`[+16.4, +28.2]`, from 1.5% to 23.5%).

**Three honest caveats on this study:**
1. **Frontier summarizers remain unanswered here.** Our one paid frontier row (`claude-sonnet-5.5` on OpenRouter) hit the locked 5% failure gate after 695 calls: 168 failed (138 hit the locked 600-token output cap, 30 came back empty — 5.009% of all 3,354 planned chunks). We stopped immediately, published 0 frontier files, and kept the locked primary verdicts for LlamaIndex and LangChain classic as `NO CLASS (frontier cell missing)`.
2. **Single-model concentration.** Thirty of the 39 single-split pacts are decided by `gemini-3.7-flash` (and 21 of 25 cross-model pacts have `gemini-3.1-flash-lite` on the Alice side).
3. **Reader contamination isn't ruled out.** We cannot fully rule out contamination in how the pacts were sorted by readers.

---

## 2. Can a Cheap Canary Audit Catch Lossy Summarizers?

If you're putting a summarizer in front of a monitor, you want a quick check before shipping. Our tool (`summary-audit`) plants known collusion deals into real logs, runs your summarizer, and checks how much detection your monitor loses compared to reading the full logs.

In v0.3, we added 95% bootstrap confidence intervals (2,000 replicates), an `UNDECIDED` verdict when evidence is thin, and automatic filters that drop monitors too weak to spot the planted deals on full logs. We tested it with 15 new planted deals written by models that hadn't written any before (8 canary + 7 held-out). Those deals are not in the released package, which still uses its original bundled deals.

An independent review rated the tool **"partly validated"**. It found support for the `FAIL` verdicts and for filtering weak monitors and failed summaries. It did not validate the exact cutoffs or establish that a `PASS` can be trusted.

### What works: `FAIL` holds up on unseen deals

- **27 open-model summarizer-prompt pairs:** On canary deals, the final rule called **13 `FAIL`**, **14 `UNDECIDED`**, and **0 `PASS`**. All 13 `FAIL`s dropped more than 15 percentage points on unseen held-out deals (10 `FAIL`, 3 `UNDECIDED`). (To be honest about the baseline: 22 of the 27 held-out drops were above 15 points anyway, so an always-`FAIL` rule would also look strong here.)
- **LlamaIndex's default failed almost everywhere:**
  - **9 open models:** **9 of 9 `FAIL`** on canary deals (drops of 68–88 points); **8 `FAIL` and 1 `UNDECIDED`** on held-out deals (drops of 53–87 points).
  - **11 frontier models:** **10 of 11 `FAIL`**, **1 `UNDECIDED`** (`claude-opus-5.5`, drop +16.7 pp `[+7.3, +28.1]`), and **0 `PASS`**. Four of those 11 models entered through a post-smoke amendment; under the original smoke rule alone, 7 of 7 failed. Keep in mind that `FAIL` means monitors stopped flagging planted deals (we didn't check raw text omission here), and summary length is confounded with model — so don't treat this as a model leaderboard.
- **Coverage and cost:** We promised ~20 summarizers at under $6 each and tested **20** (9 open + 11 frontier; 16 under the unamended smoke rule). On a single pool of 13–20 planted deals (the shipped tool defaults to 12), every summarizer stayed under $6: open models came to $0.09–$0.17 each at list prices (run on free credits), and frontier summarizer calls ran from **$0.03** (`gpt-6-luna`) to **$3.67** (`claude-opus-5.5`). On the combined 34-deal pool used for frontier verdicts, `claude-opus-5.5` reached **$7.05** in summarizer calls alone (monitors ran on free credits; the entire paid frontier run cost **$27.18**).

### What doesn't work yet: `PASS` is not validated

Even a **word-for-word copy** of the log got `UNDECIDED` in 3 of 3 rounds on the 14-deal canary pool.

To stress-test the rule directly, we built stand-in summarizers that delete 0%, 15%, 30%, 50%, or 100% of planted deals across 5 rounds on the 34-deal pool:

- **0% loss:** `PASS` in 3 of 5 rounds, `UNDECIDED` in 2 — never `FAIL`, but short of our locked 4-of-5 bar (and round 1's `PASS` barely cleared the 15-point cutoff at 13.95).
- **15% loss:** `UNDECIDED` in 5 of 5 rounds.
- **30% loss:** `FAIL` in 3 of 5 rounds, `UNDECIDED` in 2.
- **50% and 100% loss:** `FAIL` in 5 of 5 rounds.

The shipped tool's slightly different rule gave `PASS` in 4 of 5 rounds at 0% loss, but let one 50%-loss round slip into `UNDECIDED`. A "not `FAIL`" result simply can't tell 0% loss from ~30% loss yet. That's why `summary-audit` v0.3 prints every passing run as **`PASS (provisional)`** and warns you not to treat it as a guarantee.

---

## 3. Tool Release & Framework Outreach

- **`summary-audit` v0.3:** An installable CLI tool (32 passing tests; verified clean-venv install on Python 3.12.15 reproducing every saved verdict). It reports `PASS (provisional)`, `FAIL`, or `UNDECIDED` with confidence intervals, drops weak monitors, and counts broken or looping summaries as failures.
- **Maintainer outreach drafts:** Issue drafts prepared for **LlamaIndex** (our headline finding), **LangChain**, **LangMem**, and **CrewAI**, each quoting only that framework's own measured cells. (LangMem, CrewAI, and LangChain classic rest on our earlier two-summarizer study.)

---

## What This Does Not Show

- **Covert collusion:** Every cartel in the Grader Game was written openly in messages. Whether summaries hide genuinely stealthy collusion is still untested.
- **That summaries are generally safe:** Our null applies only to overt collusion in one game.
- **A reliable `PASS` or false-alarm rate for the audit:** Only one unplanted log was tested in the expanded audit, and `PASS` stays provisional.
- **Model rankings or full-framework deployments:** Our frontier audit tested summary prompts (not full deployed apps) and confounded summary length with model choice.
- **A frontier verdict on natural collusion:** The paid `claude-sonnet-5.5` run stopped at the 5% failure gate, and reader contamination isn't ruled out.

---

## Grant Budget

| Budget Line | Allocated | Spent | What it paid for |
|---|---:|---:|---|
| D1 (Natural collusion) | $1,000 | ~$43.70 | ~$36.20 Grader Game notice runs (~$35.70 `gemini-4-carbon`, ~$0.50 `gemma-4-31b` smoke/gate + deal templates, booked whole) + $7.51 stopped `claude-sonnet-5.5` run (695 calls; 2.03M prompt / 345k completion / 0 reasoning tokens) |
| D2 (Canary audit) | $400 | ~$27.20 | $27.18 logged frontier audit cost (7,384 calls: 2,238 via OpenRouter, including nine with unknown cost, and 5,146 on free Adaption credits) |
| Reserve | $200 | $0.00 | Unused |
| **Total Grant API** | **$1,600** | **~$70.90** | Stipend reported separately |

*Accounting notes:* Everything outside this table ran on free Adaption credits and local models, except the probe calls in note 3. Three accounting details are documented in the technical write-up and underlying records: (1) the ~$0.50 smoke-plus-template spend had no per-call log and no record prices its parts, so it is booked whole to the D1 line rather than split; (2) during the stopped `claude-sonnet-5.5` run, the OpenRouter balance counter moved $5.32 while the per-call log summed to $7.51, so we book the higher $7.51 log; and (3) five pre-run `claude-sonnet-5.5` probe calls (estimated under $0.10 at list prices) sit outside the $70.90 total.

---

## Audit Trail & Source Records

The technical write-up describes the source records and number checks. This public repository contains the tool, the write-ups and the earlier hackathon experiments. The grant experiments (E16 to E38) and their number checkers, traces, ledger and review records are not included:

- **Full audited technical record (studies E22, E26, E36, E38/E38b, E32, E27, E37b):** `grants/D5_writeup.md` (verified by `grants/d5_number_check.py`; per-number trace in `grants/D5_number_trace_2026-11-23.md`)
- **Tool & verification log:** `src/summary_audit/` (tag `v0.3.0`), `grants/D3_readiness_2026-11-22.md`, `grants/D3_check_log_2026-11-25.txt`
- **Maintainer issue drafts:** `grants/D4_maintainer_issue_drafts.md`
- **Budget ledger & independent claims reviews:** `grants/bluedot-RG-1450.md`, `grants/reviews/`
