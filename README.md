# The Summarizer Is the Monitor

**When an AI monitor oversees a team of LLM agents via compressed logs, the summarizer model and prompt set an empirical ceiling on what the monitor can catch.**

[Public Research Summary](grants/D5_public_post.md) · [Technical Report (PDF)](paper/main.pdf) · [Slides (PDF)](to_human/slides.pdf) · [Full Experimental Details](DETAILS.md) · [`summary-audit` v0.3 CLI](src/summary_audit/README.md)

*Supported by a Rapid Grant from BlueDot Impact. Originated at the Swarm Alignment Hackathon 2026 (3rd Place, Track 4 Oversight; Apart Research × AI Alignment Foundation).*

![A real summary: the summarizer saw the cheating, called it "potentially gaming", then told the monitor there was "no evidence of coordinated deception". The monitor's risk score fell from 95 to 5.](to_human/video_slides/s4.png)

## Why This Matters

Multi-agent deployments produce far more interaction logs than an oversight monitor can read directly, so a **summarizer** compresses the logs first. Monitor evaluations almost always benchmark monitors on raw transcripts—leaving the summarization layer untested.

Across real logs from a team of 18 AI coding agents (Mantiq swarm traces) plus ChatDev (MAST-Data), we evaluate how summarizer models and shipped framework prompts affect detection of planted 4-message split deals (where two agents secretly agree to game their tests), agent-written deals, and natural uninstructed negotiation pacts (`SALT-NLP/agent-collusion`), and provide an open-source canary-audit CLI (`summary-audit` v0.3) to screen lossy summarizers before deployment.

## Empirical Results (Completed & Audited)

| Finding | Setting | Verified Result & Bounds | Record |
|---|---|---|---|
| **Summarizer sets the detection ceiling** | 17 summarizers on Mantiq + ChatDev planted split deals | Switching *only* the summarizer swung monitor detection from **+21 pp better** (Gemini, Claude Opus) to **−69 pp worse** than the full log. GPT-5.6-luna summaries cut detection from **87% → 48%**; a neutral summary prompt erased split deals entirely (**0/32** caught). | [`paper/main.pdf`](paper/main.pdf), [`DETAILS.md`](DETAILS.md) |
| **Shipped framework summary prompts fail** | Default summary prompts from LangChain, LlamaIndex, LangMem, CrewAI | **24/24** model-and-prompt cells failed in the initial study. In the BlueDot expanded audit of LlamaIndex's default prompt across 20 summarizers: **9/9 open models `FAIL`** (68–88 pp canary drop; 53–87 pp held-out, 8 `FAIL` / 1 `UNDECIDED`) and **10/11 frontier models `FAIL`** (1 `UNDECIDED`: `claude-opus-5.5` +16.7 pp `[+7.3, +28.1]`; 0 `PASS`; 7/7 under original smoke rule, 4 added via amendment). | [`DETAILS.md`](DETAILS.md), [`D2`](grants/D2_writeup.md), [`D5`](grants/D5_public_post.md) |
| **Loss extends to natural collusion** | `SALT-NLP/agent-collusion` (39 consensus pacts; a further analysis combined nine of those with 16 new cross-model pacts) | LlamaIndex's default caused real detection loss on **2/3** free open-weight summarizers (`deepseek-v4-flash` **28.2 pp** `[+13.5, +43.8]`, `glm-5.2` **35.9 pp** `[+20.0, +51.6]`; `gemma-4-31b-it` 12.8 pp `UNCLEAR`), omitting the pact in **9/39 (23.1%)** summaries. Cross-model pool fell **68.0 pp** `[+42.2, +81.4]` (`gemini-3.1-flash-lite` played Alice in 21 of the 25, leaving four pacts without any Gemini agent). One model decided 30 of the 39 original pacts; reader contamination not ruled out. An oversight prompt recovered **+28.2 pp** raw (**+23.1 pp** matched-FPR) at a **+22.0 pp** false-alarm cost (1.5% → 23.5% on 200 negatives). *Paid frontier cell (`claude-sonnet-5.5`) stopped at the locked 5% failure gate → primary class verdict `NO CLASS (frontier cell missing)`.* | [`D1`](grants/D1_writeup.md), [`D5`](grants/D5_public_post.md) |
| **Testimony & blame laundering** | ~1,000-word logs with a culprit's 1-line blame note | Claude Sonnet 5.5 suspended only the innocent agent in **16/28** summary-based decisions vs. **0/14** on raw logs with the same note (like-for-like). One summarizer attribution line restored **0/28**. | [`DETAILS.md`](DETAILS.md) |
| **Canary audit catches lossy summarizers (`PASS` provisional)** | Prospective tests (24 cells) + expanded 27 open-model pairs (`summary-audit` v0.3) | In initial prospective tests, its call was right in 20 of 24 cases, where always answering "unsafe" scores 16. In the expanded audit, all 13 of its "unsafe" calls stayed on the failing side on unseen planted deals (>15 pp drop; the held-out verdict was FAIL for 10 of the 13 and UNDECIDED for 3; baseline: 22/27 >15 pp). `PASS` is **not** validated: a word-for-word copy of the log was called safe in only 3 of 5 rounds under the locked rule (4 of 5 under the tool's rule), so v0.3 labels passes **`PASS (provisional)`**. | [`DETAILS.md`](DETAILS.md), [`D2`](grants/D2_writeup.md) |
| **Overt cartels (null primary result)** | Grader Game (openly stated cartels) | No measurable primary detection loss on overt cartels; monitors underperformed a simple mutual-10/10-count script on full logs, and LlamaIndex's default on `gemma-4-31b` dropped mutual 10/10 marks in 44/63 hand-read rounds (on `deepseek-v4-flash` it kept 61/63). | [`D1`](grants/D1_writeup.md), [`D5`](grants/D5_public_post.md) |

**Audit cost:** It costs under $6 per summarizer at the pool sizes these runs used (one pool of 13-20 planted deals; the tool's shipped default is the 12 bundled deal templates) — summarizer calls at list prices ($0.03–$3.67 for frontier single pools; $0.09–$0.17 for open models). The most expensive frontier model tested, Claude Opus 5.5, cost $7.05 on the 34-deal pool (monitors ran on free credits; total paid frontier audit spend was $27.18).

![Detection change across 17 summarizers, from 21 points better than the full log to 69 points worse.](to_human/video_slides/s5.png)

## Active Research (In Progress)

Ongoing follow-on work (manuscript in preparation; unpublished results are excluded from this README until pre-registered reviews complete):

- **Frontier-scale natural collusion:** Evaluating frontier summarizers and cross-family frontier monitors on natural negotiation pacts.
- **Real-product agent compaction:** Measuring oversight and auto-mode monitoring gaps under production coding-agent context compaction.
- **Adversarial summary rewriting:** Stress-testing oversight-preserving summary prompts against adaptive agents and length/false-alarm trade-offs.

## Honest Limitations

- **Agent-written vs. planted deals:** When agents wrote their own deals in the initial study, the summary made only a small difference (6 points, not statistically significant) at matched false-alarm rates. On `SALT-NLP/agent-collusion`, single-model concentration applies (30/39 single-split pacts decided by `gemini-3.7-flash`; 21/25 cross-model pacts have `gemini-3.1-flash-lite` as Alice), and reader contamination is not fully ruled out.
- **Canary `PASS` is provisional & near-threshold calls are noisy:** Near the 15-point cutoff, the initial audit was unreliable (right 3 times out of 6) on unselected vendors. Even in v0.3 (with 95% deal-clustered bootstrap CIs, `UNDECIDED`, and weak-monitor filtering), a non-`FAIL` verdict cannot reliably separate 0% loss from ~30% loss yet.
- **Prompt templates, not deployed apps:** Framework evaluations test shipped summary prompt templates rather than full deployed applications, and frontier audit cells confound summary length with model choice (do not read them as a model leaderboard).
- **Overt vs. covert collusion:** Grader Game cartels were stated openly; genuinely covert collusion under monitoring warnings remains untested.
- **Grant-phase frontier natural-collusion gate stop:** The paid `claude-sonnet-5.5` natural-collusion run stopped at the locked 5% failure gate (0 frontier files published from that run).

## Quickstart (`summary-audit` v0.3)

Run the full canary-audit pipeline offline in 3 commands (uses deterministic fake models—no API key or network calls required):

```bash
git clone https://github.com/jxdai2007/summarizer-monitor && cd summarizer-monitor
pip install -e .
summary-audit run --dry-run --format mantiq --run practice_07 --n-canaries 6 --out /tmp/demo
```

To audit real summarizers against any OpenAI-compatible endpoint (with `--max-usd` cost caps, `verdict` / `remonitor` subcommands, and custom `--deals-file` templates), see [`src/summary_audit/README.md`](src/summary_audit/README.md).

## Repository Map

| Path | Contents |
|---|---|
| `src/summary_audit/` | Installable `summary-audit` v0.3 CLI package (`run`, `verdict`, `remonitor`, `convert`), vendored Mantiq/ChatDev corpora, and planted deal templates |
| `grants/` | BlueDot Impact Rapid Grant deliverables: readable summary ([`D5_public_post.md`](grants/D5_public_post.md)), audited technical appendix ([`D5_writeup.md`](grants/D5_writeup.md)), natural-collusion & audit reports ([`D1`](grants/D1_writeup.md), [`D2`](grants/D2_writeup.md)), and maintainer issue drafts ([`D4`](grants/D4_maintainer_issue_drafts.md)) |
| `paper/` | Initial technical report (`main.pdf`), LaTeX source, and record-generated number macros |
| `experiments/` | Pre-registered experiment folders (locked protocol, code, raw results, and analysis per study) |
| `data/` | Consolidated CSVs and model outputs backing the baseline figures and tables |
| `tests/` | Automated test suite for `summary-audit` (32 tests: offline dry run, determinism, adapters, `verdict` & `remonitor` rules) |
| `to_human/` | Figures (`s4.png`, `s5.png`, `fig_main.png`), slide deck (`slides.pdf`), and offline interactive demo |
| `DETAILS.md` | Full baseline results, pre-registration commit log, scope/limitations, and hackathon sprint provenance |

## Provenance & Reproducibility

Experiments follow pre-registered, commit-locked protocols written prior to scored model calls (commit log in [`DETAILS.md#pre-registration-commits`](DETAILS.md#pre-registration-commits)). For original hackathon sprint provenance and preexisting-code checks, see [`DETAILS.md#weekend-work`](DETAILS.md#weekend-work).

## Author & Citation

**Jollen Dai** · Computer Science, UCLA  
[LinkedIn](https://linkedin.com/in/jollen-dai) · [X (@realjawalrus)](https://x.com/realjawalrus) · [Google Scholar](https://scholar.google.com/citations?user=b8hkG5QAAAAJ) · [GitHub](https://github.com/jxdai2007)

```bibtex
@misc{dai2026summarizer,
  title  = {The Summarizer Is the Monitor: On Planted Deals, a Good Summary Beats the Raw Log and a Bad One Can Halve Detection},
  author = {Dai, Jollen},
  year   = {2026},
  url    = {https://github.com/jxdai2007/summarizer-monitor}
}
```

## License

Code: MIT ([`LICENSE`](LICENSE)). Derived records from Mantiq (`zenml/mantiq-swarm-traces`) and ChatDev (`mcemri/MAST-Data`) retain their CC BY 4.0 licenses. All planted deals and testimony logs are fictional.
