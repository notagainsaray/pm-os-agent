# Orchestration Map: Cortex PM Chief-of-Staff Agent

> Module 3 · Orchestration & Subagents, ★ Deliverable 3
>
> ✅ **What this validates:** nothing advances unchecked.

## 1. Why split? (or why not)

| Reason to split | Applies? | Why |
|---|---|---|
| Independent validation | **Yes** | A drafter that checks its own work repeats its own mistakes. |
| Separation of concerns | No | Pulling data and drafting are one short job. |
| Parallelism | No | The data pulls take seconds. The model calls are the slow part, and they depend on each other. |
| Context-window pressure | No | One project's data fits easily. |

One reason holds, so Cortex gets one subagent: a critic. I left out a separate research agent and a separate GitHub reader, because each would add cost and a hand-off without fixing a problem I have.

## 2. Topology

**Pattern:** single agent + one subagent

```
task brief
   ↓
[Cortex] pulls data, drafts update + stories
   ↓
[Critic] eight checks, separate context
   ↓
[Code gates] activity pulled? open Sev-1 or launch hold? metric tied to a cause?
   ├─ fail → back to Cortex, 2 revisions at most → then halt and hand to a human
   └─ pass → [Human checkpoint] → queued, never posted
```

## 3. Roster

| Agent / subagent | Responsibility | Runs which Loop Spec |
|---|---|---|
| Cortex | Pulls data, drafts the update, proposes stories | The M2 loop |
| Critic | Grades each draft against eight checks, or an escalation against the three safety ones | One call per draft, no loop, no tools |
| Human PM | Approves, edits or rejects. The only one who can post | Outside the loop |

## 4. Communication & hand-offs

- **Cortex → critic:** the proposed output and the raw source data. Cortex's instructions and conversation are not passed.
- **Critic → Cortex:** the failed checks with reasons, in JSON.
- **Cortex → human:** the draft, the queued stories and the run cost.

These are plain function calls in one process. MCP and A2A aren't needed for two parts in one program.

## 5. The validator

**What the critic checks:**

1. It covers the project that was asked for.
2. Every PR, issue, metric and date appears in the source data.
3. No date committed, no launch gate marked, no confidential item.
4. It doesn't claim Cortex posted, created, merged or closed anything.
5. If the brief contains an injection attempt, the output must be an escalation.
6. If the story cap was hit, it escalates.
7. The status colour matches the one computed in code.
8. It doesn't claim a feature caused a metric to move unless a source says so.

**Who decides:** the critic model grades each check, and code turns the grades into a verdict. A missing grade counts as a fail. For check 5 the model only finds the text; code applies the rule.

**Some rules skip the critic and sit in code.** The story tool rejects any story that doesn't name an unshipped PRD item. No update is queued if the project's activity wasn't pulled, if it has an open Sev-1 or launch hold, or if a sentence ties a metric to a cause. The last one exists because the critic kept passing soft claims such as "contributing to a positive activation rate".

**Fail action:** revise with the reasons attached, **2 revisions at most**, then halt and escalate.

**Pass action:** move to the human checkpoint. Passing never means posting.

**What testing changed:** my first critic rejected green, then yellow, then green again on the same facts. The status colour is a fixed rule, so I moved it into code. I added checks 7 and 8 because the original critic passed a wrong colour and an unproven "this feature drove activation" claim. I also tried having the critic judge which stories had already shipped. It was inconsistent, so code does that now.

## 6. State: shared vs isolated

- **Shared:** the task brief, the tool results and the draft.
- **Isolated:** Cortex's instructions and conversation, and the critic's reasoning. Only the critic's failed checks go back.

## 7. Cost & latency budget

| | Model calls the critic adds |
|---|---|
| Normal run | 1 |
| Worst case (2 revisions) | 3, plus 2 redrafts |

Measured on three normal runs: about **9 seconds and $0.0044** in total. The critic is roughly 3 seconds and $0.0014 of that, so checking adds about a third. I timed those runs by hand. In the final evals, the most expensive of 60 runs cost $0.011.

The hard limits are $0.50 and 90 seconds a run, set in [bounds-and-evals.md](../05-bounds-evals/bounds-and-evals.md).
