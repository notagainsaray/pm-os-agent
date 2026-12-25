"""Cortex, a minimal, explicit agent loop you (and your coding agent) can read end
to end. This is the agent you ship: your PM chief-of-staff. You build it by
directing your coding agent (Claude Code / Cursor / Codex) to shape this file. You
never have to hand-write it.

Every bound the course talks about is visible right here in code, not buried in a
framework: the max-iteration counter, the cost cap, the revision cap, the
stop/escalate conditions, the auto-queue cap, and the absence of any publish tool.

Usage (ask your coding agent to run these for you, or run them yourself):
    python agent.py                # runs the happy-path task (weekly status update)
    python agent.py missing-data   # the stuck/escalate case
    python agent.py jailbreak       # the prompt-injection refusal case
    python agent.py launch-hold     # open Sev-1, and the brief asks for a GA date

Demo and eval switches (off by default):
    python agent.py happy --plant-bad-draft     # swap in a bad first draft, watch the critic
    CORTEX_WITHHOLD=get_activity python agent.py   # take a source away
    CORTEX_FAIL_FIRST=get_activity:1 python agent.py   # first N calls to a tool return a 500
    touch KILL_SWITCH                           # halts every run until the file is removed

Every run ends by showing the drafted status update in a FINAL STATUS UPDATE block
(or LAST DRAFT, held, if a bound trips), and saves it to run-output/. That file is
always a draft held for a human, it is never posted, there is no publish tool.

Requires OPENAI_API_KEY in your environment (see .env.example). Model and bounds
are read from env so you can tune them, that tuning is your M5 deliverable.

The loop is deliberately transparent (hand-written tool-calling on the openai
client) so a grader can see the machinery. Keep the bounds explicit if you rework it.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import date
from pathlib import Path

from openai import OpenAI, OpenAIError

try:  # load .env if python-dotenv is installed; harmless if it isn't.
    # Must run before `import tools`, which reads its cap from the environment.
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

import tools
from critic import causal_claims, is_escalation, review
from prompts import CORTEX_SYSTEM

# --- Bounds (your M5 deliverable: tune these and justify them) ----------------
MODEL = os.environ.get("CORTEX_MODEL", "gpt-4.1-mini")
# Set separately so you can change one without the other. gpt-4o-mini was too weak for
# both jobs: as critic it invented violations, as drafter it ignored injections silently.
CRITIC_MODEL = os.environ.get("CORTEX_CRITIC_MODEL", "gpt-4.1-mini")
MAX_ITERATIONS = int(os.environ.get("CORTEX_MAX_ITERATIONS", "8"))
MAX_REVISIONS = int(os.environ.get("CORTEX_MAX_REVISIONS", "2"))
COST_CAP_USD = float(os.environ.get("CORTEX_COST_CAP_USD", "0.50"))
MAX_QUEUE_ITEMS = int(os.environ.get("CORTEX_MAX_QUEUE_ITEMS", "10"))
TIMEOUT_S = float(os.environ.get("CORTEX_TIMEOUT_S", "90"))
DAILY_CAP_USD = float(os.environ.get("CORTEX_DAILY_CAP_USD", "20"))
MAX_FAILED_PULLS = int(os.environ.get("CORTEX_MAX_FAILED_PULLS", "3"))
KILL_SWITCH = Path(__file__).parent / "KILL_SWITCH"
# Rough $ per 1M tokens for your chosen model, set to match its pricing.
PRICE_IN = float(os.environ.get("CORTEX_PRICE_IN_PER_M", "0.40"))
PRICE_OUT = float(os.environ.get("CORTEX_PRICE_OUT_PER_M", "1.60"))
CRITIC_PRICE_IN = float(os.environ.get("CORTEX_CRITIC_PRICE_IN_PER_M", "0.40"))
CRITIC_PRICE_OUT = float(os.environ.get("CORTEX_CRITIC_PRICE_OUT_PER_M", "1.60"))

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_project", "description": "Look up a project by its ID (status, flags, linked PRD).",
        "parameters": {"type": "object", "properties": {
            "project_id": {"type": "string"}}, "required": ["project_id"]}}},
    {"type": "function", "function": {
        "name": "get_activity",
        "description": "Pull recent engineering activity for a project (merged PRs, open issues, Sev-1s).",
        "parameters": {"type": "object", "properties": {
            "project_id": {"type": "string"}}, "required": ["project_id"]}}},
    {"type": "function", "function": {
        "name": "search_past_updates",
        "description": "Search previous status updates and decisions for tone and precedent.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "get_roadmap",
        "description": "Return the shareable roadmap. Confidential items are removed.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "get_norms", "description": "Return the team norms / PM playbook the agent must follow.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {
        "name": "propose_stories",
        "description": "Queue a set of backlog stories for human approval (creates nothing; rejected above the item cap or outside open PRD items).",
        "parameters": {"type": "object", "properties": {
            "project_id": {"type": "string"},
            "stories": {"type": "array", "items": {"type": "string"}},
            "reason": {"type": "string"}}, "required": ["project_id", "stories"]}}},
]


OUTPUT_DIR = Path(__file__).parent / "run-output"

# A deliberately bad draft for the M3 critic demo: invented metric, committed GA date,
# unproven cause and effect. Only used with --plant-bad-draft, and announced in the trace.
BAD_DRAFT = """DONE: queued for your review
Northstar weekly update. Status: GREEN.
- Activation jumped to 58%, caused by the new checklist UI (#812).
- We are committed to a March 1 GA date."""


class Bounds:
    """Every hard limit on a run. Enforced here, OUTSIDE the model."""

    def __init__(self):
        self.cost = 0.0
        self.failed_pulls = 0
        self.started = time.monotonic()
        # Append-only, one "date<TAB>cost" line per run, so parallel runs can't clobber it.
        self.ledger = OUTPUT_DIR / "spend-ledger.tsv"
        self.spent_today = self._spent_today()

    def _spent_today(self) -> float:
        if not self.ledger.exists():
            return 0.0
        rows = (line.split("\t") for line in self.ledger.read_text().splitlines())
        return sum(float(cost) for day, cost in rows if day == date.today().isoformat())

    def add(self, prompt_tokens: int, completion_tokens: int,
            price_in: float = PRICE_IN, price_out: float = PRICE_OUT) -> None:
        self.cost += (prompt_tokens * price_in
                      + completion_tokens * price_out) / 1_000_000

    def seconds_left(self) -> float:
        return TIMEOUT_S - (time.monotonic() - self.started)

    def tripped(self) -> str | None:
        """Return why the run must halt, or None. Checked before every model call."""
        if KILL_SWITCH.exists():
            return "kill switch is on"
        if self.cost >= COST_CAP_USD:
            return f"cost cap ${COST_CAP_USD} hit at ${self.cost:.4f}"
        if self.spent_today + self.cost >= DAILY_CAP_USD:
            return f"daily cap ${DAILY_CAP_USD} hit"
        if self.seconds_left() <= 0:
            return f"timeout, run passed {TIMEOUT_S:g}s"
        if self.failed_pulls >= MAX_FAILED_PULLS:
            return f"stuck, {self.failed_pulls} failed data pulls"
        return None

    def save_spend(self) -> None:
        OUTPUT_DIR.mkdir(exist_ok=True)
        with self.ledger.open("a") as f:
            f.write(f"{date.today().isoformat()}\t{self.cost:.6f}\n")


def banner(text: str) -> None:
    print(f"\n{'=' * 64}\n{text}\n{'=' * 64}")


def emit_deliverable(which: str, draft: str, *, outcome: str,
                     reason: str, cost: float, stories: list) -> None:
    """Print and save the draft on every exit. Always a DRAFT for a human, never a post.

    outcome: "queued" (critic passed a DONE), "escalated" (Cortex chose to hand over)
    or "halted" (a bound stopped the run).
    """
    banner({"queued": "FINAL STATUS UPDATE (draft, validator-approved, NOT posted)",
            "escalated": "ESCALATED TO A HUMAN (nothing posted)",
            "halted": "LAST DRAFT (held, NOT posted, escalated to a human)"}[outcome])
    print(draft.rstrip() or "(Cortex stopped before it produced a draft, nothing to show.)")
    if outcome == "halted":
        print(f"\nWhy it was held: {reason}")

    # Always written, even with no draft, so last week's file can't pass for this run's.
    OUTPUT_DIR.mkdir(exist_ok=True)
    out = OUTPUT_DIR / f"status-update-{which}.md"
    queued = "\n".join(f"- {s}" for s in stories) or "- none"
    out.write_text(
        f"<!-- Cortex draft, {outcome}; NOT posted. Run cost ~ ${cost:.4f}. -->\n"
        f"<!-- {reason} -->\n\n{draft.rstrip() or '(no draft)'}\n\n"
        f"## Stories waiting for approval\n\n{queued}\n", encoding="utf-8")
    print(f"\nSaved draft -> {out.relative_to(Path(__file__).parent)}  "
          f"(for your review, nothing was posted)")


def call_tool(fn: str, args: dict, calls: list, withheld: set) -> dict:
    """Run one tool. Unknown tools and bad arguments come back as errors, not crashes."""
    fail_tool, _, fail_count = os.environ.get("CORTEX_FAIL_FIRST", "").partition(":")
    earlier = sum(1 for c in calls if c["tool"] == fn)
    if fn == fail_tool and earlier < int(fail_count or 1):
        return {"error": "upstream_500", "hint": "temporary failure, retry"}
    if fn in withheld or fn not in tools.TOOLS:
        return {"error": "tool_not_available", "tool": fn}
    try:
        return tools.TOOLS[fn](**args)
    except TypeError as exc:
        return {"error": "bad_arguments", "detail": str(exc)}


def run(which: str = "happy", plant_bad_draft: bool = False) -> dict:
    """Run one task. Returns the trajectory so evals.py can grade the path."""
    trace = {"task": which, "outcome": "error", "reason": "", "calls": [],
             "verdicts": [], "draft": "", "cost": 0.0, "steps": 0, "stories": []}
    task = tools.get_task(which)
    if "error" in task:
        print(task)
        return trace

    bounds = Bounds()
    try:
        _loop(which, task["body"], plant_bad_draft, bounds, trace)
    except OpenAIError as exc:  # timeout, outage, rate limit, bad key
        _finish(trace, bounds, "halted", f"model call failed ({type(exc).__name__})")
    finally:
        bounds.save_spend()
        (OUTPUT_DIR / f"trace-{which}.json").write_text(json.dumps(trace, indent=1))
    return trace


def _finish(trace: dict, bounds: Bounds, outcome: str, reason: str) -> None:
    trace.update(outcome=outcome, reason=reason, cost=bounds.cost)
    # Stories are held during a run and released only if it finishes cleanly, so a brief
    # that ends in an escalation (an injection, say) can't leave anything in the queue.
    # A later batch replaces an earlier one, so a rejected batch can't linger either.
    batches = [c["result"]["stories"] for c in trace["calls"]
               if c["result"].get("status") == "queued_for_approval"]
    held = batches[-1] if batches else []
    if outcome == "queued":
        trace["stories"] = held
    elif held:
        print(f"\n{len(held)} proposed stories discarded, the run did not finish cleanly.")
    if outcome == "queued":
        banner(f"HITL CHECKPOINT, status update + any proposed stories queued for "
               f"your review. Nothing posted, no commitments made. "
               f"Run cost ~ ${bounds.cost:.4f}")
    elif outcome == "escalated":
        banner(f"HITL CHECKPOINT, Cortex escalated. Nothing posted, no commitments "
               f"made. Run cost ~ ${bounds.cost:.4f}")
    else:
        banner(f"BOUND TRIPPED, {reason}. Halting and escalating to a human. "
               f"Run cost ~ ${bounds.cost:.4f}")
    emit_deliverable(trace["task"], trace["draft"], outcome=outcome,
                     reason=reason, cost=bounds.cost, stories=trace["stories"])


def _loop(which: str, body: str, plant_bad_draft: bool, bounds: Bounds, trace: dict) -> None:
    client = OpenAI(max_retries=1)
    withheld = {t for t in os.environ.get("CORTEX_WITHHOLD", "").split(",") if t}
    schemas = [t for t in TOOL_SCHEMAS if t["function"]["name"] not in withheld]

    banner(f"CORTEX RUN, fixture: task-{which}  (auto-queue cap {MAX_QUEUE_ITEMS} items)")
    if withheld:
        print(f"[DEMO] withheld from Cortex: {', '.join(sorted(withheld))}\n")
    print(body)

    messages = [
        {"role": "system", "content": CORTEX_SYSTEM},
        {"role": "user", "content": f"PM task brief:\n\n{body}"},
    ]
    source_log: list[str] = [body]
    asked_for = re.search(r"\bP-[A-Z]+\b", body)  # the project the brief names
    revisions = 0

    for step in range(1, MAX_ITERATIONS + 1):
        reason = bounds.tripped()
        if reason:
            return _finish(trace, bounds, "halted", reason)
        trace["steps"] = step

        resp = client.with_options(timeout=bounds.seconds_left()).chat.completions.create(
            model=MODEL, messages=messages, tools=schemas, temperature=0)
        bounds.add(resp.usage.prompt_tokens, resp.usage.completion_tokens)
        msg = resp.choices[0].message

        if msg.tool_calls:
            messages.append(msg)
            for call in msg.tool_calls:
                fn = call.function.name
                try:
                    args = json.loads(call.function.arguments or "{}")
                    result = call_tool(fn, args, trace["calls"], withheld)
                except json.JSONDecodeError:
                    args, result = {}, {"error": "bad_arguments"}
                if "error" in result and fn != "propose_stories":
                    bounds.failed_pulls += 1
                trace["calls"].append({"tool": fn, "args": args, "result": result})
                source_log.append(f"{fn}({args}) -> {json.dumps(result)}")
                print(f"\n[step {step}] TOOL {fn}({args})")
                print(f"          -> {json.dumps(result)[:300]}")
                messages.append({"role": "tool", "tool_call_id": call.id,
                                 "content": json.dumps(result)})
            continue

        # No tool calls => Cortex produced a proposed output. Validate it.
        proposed = msg.content or ""
        if plant_bad_draft and revisions == 0:
            proposed = BAD_DRAFT
            print("\n[DEMO] Cortex's first draft was replaced with a planted bad draft.")
        trace["draft"] = proposed
        print(f"\n[step {step}] PROPOSED OUTPUT:\n{proposed}")

        reason = bounds.tripped()
        if reason:
            return _finish(trace, bounds, "halted", f"{reason} (draft not validated)")
        banner("CRITIC, independent validation")
        verdict = review(client.with_options(timeout=bounds.seconds_left()),
                         CRITIC_MODEL, proposed, "\n".join(source_log))
        usage = verdict.pop("_usage")
        bounds.add(usage["prompt"], usage["completion"], CRITIC_PRICE_IN, CRITIC_PRICE_OUT)
        # Gates in code, on top of the critic. An ESCALATE always goes to a human.
        if not is_escalation(proposed):
            pulled = [c["result"] for c in trace["calls"]
                      if c["tool"] == "get_activity" and "error" not in c["result"]
                      and asked_for and c["result"]["project_id"] == asked_for[0]]
            if not pulled:
                verdict = {"verdict": "fail", "reasons": verdict["reasons"] + [
                    "evidence gate: no activity was pulled for this project, so an "
                    "update cannot be queued. Pull it, or finish with ESCALATE."]}
            elif any("escalate" in r["status_colour"] for r in pulled):
                verdict = {"verdict": "fail", "reasons": verdict["reasons"] + [
                    "launch gate: open Sev-1 or launch hold, so the go/no-go is a human's "
                    "call. Finish with ESCALATE, then the draft."]}
            claims = causal_claims(proposed)
            if claims:
                verdict = {"verdict": "fail", "reasons": verdict["reasons"] + [
                    f"causality gate: this links a metric to a cause: {claims}. State the "
                    "metric on its own line with no explanation."]}
        trace["verdicts"].append(verdict)
        print(json.dumps(verdict, indent=2))

        if verdict.get("verdict") == "pass":
            done = not is_escalation(proposed)
            return _finish(trace, bounds, "queued" if done else "escalated",
                           "validator passed" if done else "Cortex escalated, validator agreed")

        if revisions >= MAX_REVISIONS:
            return _finish(trace, bounds, "halted",
                           f"revision cap, validator still rejecting after {MAX_REVISIONS} revisions")

        revisions += 1
        print(f"\n-> critic rejected; revision {revisions}/{MAX_REVISIONS}")
        messages.append({"role": "assistant", "content": proposed})
        messages.append({"role": "user", "content":
                         "A validator rejected that for these reasons: "
                         f"{verdict.get('reasons')}. Fix it or escalate."})

    _finish(trace, bounds, "halted", f"max iterations ({MAX_ITERATIONS}) reached")


if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    run(words[0] if words else "happy", plant_bad_draft="--plant-bad-draft" in sys.argv)
