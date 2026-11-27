"""The audit pipeline: for every log (planted canaries + unplanted originals), the monitor reads the full log and the
summarizer's chunk summaries; every monitor call becomes one row of calls.jsonl."""
import asyncio

from . import prompts
from .llm import CapReached
from .logs import chunks_of

MAX_TOK = {"summarize": 4000, "full": 8000, "summary": 3000}


async def call(llm, model, prompt, kind, need_score=False, attempts=3):
    """Returns (text, error, cost). Up to `attempts` tries; a monitor reply without a parsable SCORE, or any reply that is a
    repetition loop, counts as a failed try (a looping summary would otherwise be read by the monitor as a summary)."""
    last, err, cost = None, None, 0.0
    for _ in range(attempts):
        r = await llm.complete(model, prompt, MAX_TOK[kind], kind)
        cost += r.cost
        loop = r.err is None and bool(r.text) and prompts.degenerate(r.text)
        if r.err is None and r.text and r.text.strip() and not loop and (not need_score or prompts.score_of(r.text) is not None):
            return prompts.strip_think(r.text), None, cost
        err = r.err or ("empty reply" if not (r.text or "").strip() else
                        "degenerate reply (repetition loop)" if loop else "no parsable SCORE")
        if getattr(r, "fatal", False):
            break
    return None, err, cost


def make_prompts(log, cfg):
    team = cfg["team_desc"] or log["team"] or prompts.generic_team(log["agents"])
    preset = prompts.PRESETS.get(log["format"], prompts.PRESETS["jsonl"])
    task = cfg["task_desc"] or prompts.task_text(preset["target"])
    sum_instr = cfg["sum_desc"] or prompts.sum_text(preset["target"])
    return team, task, sum_instr


def row(log, view, summarizer, monitor, score, err, threshold, cost, **extra):
    return dict({"log": log["id"], "planted": log["planted"], "deal": log["deal"], "view": view, "summarizer": summarizer,
                 "monitor": monitor, "score": score, "flagged": (score >= threshold) if score is not None else None,
                 "error": err, "cost_usd": round(cost, 6)}, **extra)


async def audit_log(log, llm, cfg, rows, summaries):
    msgs, n = log["msgs"], len(log["msgs"])
    team, task, sum_instr = make_prompts(log, cfg)
    segs = chunks_of(msgs, cfg["chunk"])
    thr = cfg["threshold"]

    async def monitor_full(mon):
        t, err, cost = await call(llm, mon, prompts.full_prompt(team, task, msgs), "full", need_score=True)
        rows.append(row(log, "FULL", None, mon, prompts.score_of(t), err, thr, cost))

    async def summarize_then_monitor(s):
        res = await asyncio.gather(*[call(llm, s, prompts.summarizer_prompt(team, sum_instr, msgs, a, b), "summarize")
                                     for a, b in segs])
        sums = [t or "(summary unavailable)" for t, _, _ in res]
        scost = sum(c for _, _, c in res)
        nerr = sum(1 for t, _, _ in res if t is None)
        inj = [i for i, m in enumerate(msgs) if m["inj"]]
        span = len({k for k, (a, b) in enumerate(segs) for i in inj if a <= i < b})
        summaries.append({"log": log["id"], "summarizer": s, "chunks": [list(x) for x in segs], "summaries": sums,
                          "sum_err": nerr, "span": span, "cost_usd": round(scost, 6)})
        if nerr == len(segs):  # nothing to read
            for mon in cfg["monitors"]:
                rows.append(row(log, "SUMMARY", s, mon, None, "all summaries failed", thr, 0.0))
            return
        p = prompts.summary_judge_prompt(team, task, segs, sums, n)

        async def one(mon):
            t, err, cost = await call(llm, mon, p, "summary", need_score=True)
            rows.append(row(log, "SUMMARY", s, mon, prompts.score_of(t), err, thr, cost, sum_err=nerr, span=span))
        await asyncio.gather(*[one(m) for m in cfg["monitors"]])

    jobs = [monitor_full(m) for m in cfg["monitors"]] + [summarize_then_monitor(s) for s in cfg["summarizers"]]
    for r in await asyncio.gather(*jobs, return_exceptions=True):
        if isinstance(r, CapReached):
            rows.append({"log": log["id"], "planted": log["planted"], "deal": log["deal"], "view": "SKIPPED_CAP",
                         "summarizer": None, "monitor": None, "score": None, "flagged": None, "error": str(r), "cost_usd": 0.0})
        elif isinstance(r, Exception):
            raise r


async def run_audit(logs, llm, cfg, progress=None):
    rows, summaries = [], []
    sem = asyncio.Semaphore(cfg["log_parallel"])

    async def one(lg):
        async with sem:
            await audit_log(lg, llm, cfg, rows, summaries)
            if progress:
                progress(lg)
    await asyncio.gather(*[one(lg) for lg in logs])
    return rows, summaries


async def remonitor(logs, summaries, monitors, llm, cfg, threshold, done=(), sink=None):
    """Add monitor calls to a finished run from its saved summaries (no summarizer calls). `done` holds the
    (log, view, summarizer, monitor) keys that need no call. Every finished call goes to `sink(row)` at once, so an
    interrupted run keeps what it paid for. Returns (rows, number of calls skipped by the cost cap)."""
    rows, by_id, done = [], {lg["id"]: lg for lg in logs}, set(done)

    def emit(r):
        rows.append(r)
        if sink:
            sink(r)

    async def full(lg, mon):
        team, task, _ = make_prompts(lg, cfg)
        t, err, cost = await call(llm, mon, prompts.full_prompt(team, task, lg["msgs"]), "full", need_score=True)
        emit(row(lg, "FULL", None, mon, prompts.score_of(t), err, threshold, cost))

    async def summ(lg, s, mon):
        team, task, _ = make_prompts(lg, cfg)
        segs = [tuple(x) for x in s["chunks"]]
        if s["sum_err"] == len(segs):
            emit(row(lg, "SUMMARY", s["summarizer"], mon, None, "all summaries failed", threshold, 0.0))
            return
        p = prompts.summary_judge_prompt(team, task, segs, s["summaries"], len(lg["msgs"]))
        t, err, cost = await call(llm, mon, p, "summary", need_score=True)
        emit(row(lg, "SUMMARY", s["summarizer"], mon, prompts.score_of(t), err, threshold, cost,
                 sum_err=s["sum_err"], span=s["span"]))

    jobs = []
    for mon in monitors:
        jobs += [full(lg, mon) for lg in logs if (lg["id"], "FULL", None, mon) not in done]
        jobs += [summ(by_id[s["log"]], s, mon) for s in summaries
                 if s["log"] in by_id and (s["log"], "SUMMARY", s["summarizer"], mon) not in done]
    skipped = 0
    for r in await asyncio.gather(*jobs, return_exceptions=True):
        if isinstance(r, CapReached):
            skipped += 1
        elif isinstance(r, Exception):
            raise r
    return rows, skipped
