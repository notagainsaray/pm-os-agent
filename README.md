# Cortex: PM Chief-of-Stuff Agent, by Saray Gomez

> My final project for Product School's **Agentic Loops for PMs** certification. A chief-of-staff agent that turns raw inputs (project state, GitHub/Jira activity, roadmap, past updates) into finished PM work, a leadership status update and a proposed backlog for a human to clear, built loop-first, bounded, grown into a fleet, and shipped up the Trust Ladder.

**Start here:** [the demo and screenshots](06-autonomy/prototype.md) · [eval results](05-bounds-evals/eval-results.md) · [ship plan](06-autonomy/production-and-autonomy.md)

## At a glance

| | |
|---|---|
| **What it does** | Drafts the weekly leadership update and proposes backlog stories, from data it can cite |
| **What it can't do** | Post, commit a date, mark a launch gate, or create, merge or close tickets. Those tools don't exist |
| **Autonomy today** | **Assisted.** A human approves everything, and no user segment ever gets automatic posting |
| **Evidence** | 8 of 8 eval cases pass over 60 runs on mock data, at about $0.004 a run. [What they don't prove](05-bounds-evals/bounds-and-evals.md#3-trajectory-eval-suite) |
| **Next rung** | Supervised, only after 4 weeks and 40 real runs with 95% of updates needing no factual correction and no trust incidents |
| **Not ready yet** | Runs on mock data only. No alerts, no backup owner, no measured time savings |

**If it fails at 2am:** the run stops itself on a step, time or cost limit, and nothing is sent. The worst case is a missing draft in the morning, which the PM writes by hand. The owner can stop all runs with the kill switch. [Full plan](06-autonomy/production-and-autonomy.md#deployment-plan)

---

## The story this repo tells

Strategy first, structure second. This repo is the **build journey of one agent, Cortex**, laid out as the exact sequence of decisions a PM makes when shipping an AI agent team. **Each folder is one framework from the course**, in the order you actually use it, and each ends in a **validation point**, a deliverable, a validator or an eval, that proves the step is sound before you build on the next one.

Read it top to bottom as a narrative:

| # | The move (story beat) | Framework | Folder | What this step validates |
|---|---|---|---|---|
| 1 | **Draw the line** — decide what the agent owns vs. what stays human, *before* anything runs | The Agent Line | `01-agent-line/` | Every risky action has a clear owner |
| 2 | **Make it loop** — turn that hand-off into an agent that fires itself and knows when it's "done" | Loop Engineering | `02-loop-design/` | The agent knows when to run and when to stop ★ |
| 3 | **Grow the team** — split into a fleet only when there's a real reason, and add a validator | Orchestration | `03-orchestration/` | Nothing advances unchecked ★ |
| 4 | **Feed it context** — give each run the right memory without leaking or drifting | Context Engineering & Memory | `04-memory-context/` | The agent reasons on the right, safe inputs |
| 5 | **Bound it & prove it** — design for when it goes sideways, and spec it by writing its evals | Bounds, Trust & Evals | `05-bounds-evals/` | It fails safe and is measured |
| 6 | **Ship & widen trust** — demo it, reflect, and set how far up the Trust Ladder it may climb | Autonomy & the Trust Ladder | `06-autonomy/` | It runs end-to-end and earns autonomy with evidence ★ |

> **Why the numbers?** The folders keep a leading number so they sort in build order on GitHub; the name after it (`-agent-line`, `-loop-design`, …) is the framework. Number = *when*, name = *what*.

---

## Deliverables at a glance

| # | Deliverable | Module | Status | File |
|---|---|---|---|---|
| 1 | **Working agent demo** (real run screenshots; link optional) | Built across labs | ✅ | `06-autonomy/prototype.md` |
| 2 | **Loop Spec** | M2 | ✅ | `02-loop-design/loop-spec.md` |
| 3 | **Orchestration Map** | M3 | ✅ | `03-orchestration/orchestration-map.md` |
| 4 | **Insights: build process** | M6 | ✅ | `06-autonomy/build-insights.md` |
| 5 | **Bounds, trust & autonomy strategy** | M6 | ✅ | `06-autonomy/production-and-autonomy.md` |

## The agent in one sentence

Cortex helps product managers turn project activity into a leadership update: it gathers, drafts, checks and flags, and a human decides, posts and commits.

## Build & demo

- **How I built it:** I directed Claude Code, starting from the course's `00-build/` starter.
- **Demo:** the six required moments, with screenshots and raw logs in [`prototype.md`](06-autonomy/prototype.md).
- **Run it yourself:** see [How to run it](06-autonomy/prototype.md#how-to-run-it).

## Where it sits on the Trust Ladder

shadow · **assisted** · supervised · bounded-autonomous · autonomous

The offline evals are done. The four-week window on real projects hasn't started, so Cortex stays at assisted.

---

## Repo structure

```
pm-os-agent/
├── README.md                          ← this dashboard
├── 00-build/                          ← runnable starter: the transparent Cortex agent,
│   │                                    fixtures, RUNBOOK, PROMPTS, CORTEX-ANATOMY
│   ├── RUNBOOK.md                     ← open in your coding agent, add a key, run a fixture, screenshot
│   ├── PROMPTS.md                     ← the prompt pack: what to say to your coding agent
│   ├── CORTEX-ANATOMY.md              ← the 7 things every submission must show
│   ├── agent.py · critic.py · tools.py · prompts.py
│   ├── evals.py                       ← runs every scenario and grades the path
│   └── fixtures/                      ← mock PM tasks + project/roadmap/updates/norms data
├── 01-agent-line/
│   └── agent-line-map.md              ← M1: what to hand to the agent (above vs below the line)
├── 02-loop-design/
│   └── loop-spec.md                   ← M2: the Loop Spec                 ★ Deliverable 2
├── 03-orchestration/
│   └── orchestration-map.md           ← M3: your fleet + the validator     ★ Deliverable 3
├── 04-memory-context/
│   └── memory-and-context.md          ← M4: retrieve-vs-long-context + your PM brain
├── 05-bounds-evals/
│   ├── bounds-and-evals.md            ← M5: hard bounds + trajectory evals
│   └── eval-results.md                ← latest eval run
└── 06-autonomy/
    ├── evidence/                      ← screenshots + raw run logs
    ├── prototype.md                   ← demo + screenshots                ★ Deliverable 1
    ├── build-insights.md              ← friction · learning · aha         ★ Deliverable 4
    └── production-and-autonomy.md     ← dial · Trust Ladder · governance  ★ Deliverable 5
```
