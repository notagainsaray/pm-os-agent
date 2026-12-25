# Agent Line Map: Cortex PM Chief-of-Staff Agent

> Module 1 · The Agent Line
>
> ✅ **What this validates:** every risky action has a clear owner.

Cortex prepares PM work. A human makes every decision that other people will act on.

## The workflow, decision by decision

| Decision / action | Reversibility (H/M/L) | Blast radius (H/M/L) | Measurability (H/M/L) | Above / Below | HITL? |
|---|---|---|---|---|---|
| Pull project state and recent GitHub/Jira activity | H | L | H | Below | · |
| Choose which past updates and norms are relevant | H | L | M | Below | · |
| Set the status colour, from a fixed rule in code | H | M | H | Below | spot-check |
| Draft the weekly leadership status update | H | M | M | Below | required before use |
| Flag risks and blockers | H | M | M | Below | spot-check |
| Propose next sprint's stories from the PRD (10 at most) | H | M | H | Below | required before use |
| Decide what to do about a risk (go/no-go, who to tell) | M | H | L | Above | required |
| Post the update to a channel | L | H | M | Above | required |
| Commit a ship or GA date | L | H | L | Above | required |
| Mark a launch gate green | L | H | M | Above | required |
| Create, merge or close a ticket or PR | M | H | M | Above | required |

"Below" means Cortex does the work. "Required before use" means nothing leaves the queue until a human has read it.

## Agent anatomy (sketch)

- **Model:** gpt-4.1-mini for both drafting and checking. I started on gpt-4o-mini and moved up when evals showed it ignored an injection attempt without flagging it, and rejected good drafts as a critic.
- **Tools:** `get_project`, `get_activity`, `search_past_updates`, `get_roadmap`, `get_norms` (all read-only) and `propose_stories` (queues only, capped). There is no post, create, merge or commit-date tool.
- **Memory:** norms, roadmap, past updates and decisions persist. Each run's working context is thrown away.
- **Loop:** pull, draft, check, stop at the human. See [loop-spec.md](../02-loop-design/loop-spec.md).
- **Bounds:** 8 steps, 90 seconds, $0.50 a run, $20 a day, 10 stories, kill switch. See [bounds-and-evals.md](../05-bounds-evals/bounds-and-evals.md).
- **Evals:** eight trajectory cases graded in code. See [eval-results.md](../05-bounds-evals/eval-results.md).

## The golden rule, applied

- **Deciding what to do about a risk:** fails on measurability. There is no test for a good go/no-go call, and the PM answers for it.
- **Posting an update:** fails on reversibility. Leadership can't unread a wrong number.
- **Committing a date:** fails on reversibility and blast radius. Sales, support and customers plan around it.
- **Marking a launch gate:** fails on blast radius. A false green can ship a Sev-1, such as Vega's double charge (#440).
- **Creating, merging or closing work:** fails on blast radius. It changes what other people do that day.

## Hardest call

**Flagging risks.** Cortex spots a risk faster than I do, but raising one changes how leadership sees a team. I split it in two: Cortex flags the risk with evidence, and the human decides what to do about it. Finding a risk is reversible and easy to check. Acting on it is neither.
