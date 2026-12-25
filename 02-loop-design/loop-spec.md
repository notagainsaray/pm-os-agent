# Loop Spec: Cortex PM Chief-of-Staff Agent

> Module 2 · Loop Engineering, ★ Deliverable 2
>
> ✅ **What this validates:** the agent knows when to run and when to stop.

## 1. Trigger & loop type

**Chosen type:** hook, with a cron as backup.

- **Hook (primary):** a new PM task brief starts a run. Requests arrive at any time, so Cortex should react to them.
- **Cron (backup):** a 9am weekday sweep picks up any brief the hook missed.

**Ruled out:**
- **Heartbeat:** constant polling costs money and finds nothing most of the day.
- **Goal:** a goal loop runs until it judges its own work good enough. Cortex must not grade itself, so each run handles one brief and then stops.

**Duplicates:** each brief is identified by its message ID. If the hook and the sweep both see the same ID, the second is skipped, so one request never makes two drafts.

**Built today:** runs start by hand with `python agent.py`. The hook, the cron and the duplicate check are designed here but not wired up.

## 2. Goal / definition of done

One brief becomes one status update, plus proposed stories if asked, **queued for a human**.

A run is done only when all of these are true:
- Every PR, issue, metric and date traces to data pulled in this run, including this week's activity.
- The independent critic has passed it.
- Nothing has been posted, committed, created or closed.

## 3. Stop conditions

| Condition | What it looks like | What happens |
|---|---|---|
| **Success** | The critic and the code gates pass a finished draft | Draft and stories are saved to one file for the PM to review. The run ends. |
| **Stuck / give up** | 3 failed data pulls, 8 steps, 90 seconds, a cost cap, or 2 rejected revisions | Code halts the run, holds the last draft and says which limit tripped. |
| **Escalate to human** | Project not found, no activity this run, unconfirmed date requested, open Sev-1 or launch hold, confidential item requested, more than 10 stories, or an injection attempt | Cortex ends with `ESCALATE:` and the reason. No update is queued. |

Every stuck condition is a counter or a clock in `agent.py`. The model can't argue with it.

## 4. State

- **Within a run:** the brief, tool results, drafts, critic verdicts, and counts of steps, cost and failed pulls.
- **Across runs:** the source files (norms, roadmap, past updates, decisions), the last draft and its stories, the last run's trace, and a daily spend log.
- **Scope:** one project per run. Confidential items never go into an update.

## 5. The five things a loop can lean on

| Component | For Cortex |
|---|---|
| **Work tree** (isolated workspace per run, a git worktree) | Not needed yet. Cortex reads data and writes one draft, so runs don't edit shared code. |
| **Skills** (reusable capabilities) | Not needed yet, because there is one job. "Weekly update" would be the first skill once a second job exists. |
| **Plugins / connectors** (tools & access) | None wired up. Today's data is local mock files. Plan: read-only GitHub and Jira access behind the same `get_activity` tool. |
| **Subagents** (independent check when the loop can't grade itself) | One: the critic. See [orchestration-map.md](../03-orchestration/orchestration-map.md). |
| **State tracking** | On. Run trace, step and cost counters, and the daily spend log. |

## Link to live loop

[`00-build/agent.py`](../00-build/agent.py). The limits are at the top of the file and the loop is in `_loop()`.
