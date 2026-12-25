# Context Engineering & Memory: Cortex PM Chief-of-Staff Agent

> Module 4 · Context Engineering & Memory
>
> ✅ **What this validates:** the agent reasons on the right, safe inputs.

## 1. Context budget

What each step receives, in priority order. If space runs short, cut from the bottom.

1. **Cortex's rules:** always, in full.
2. **Task brief:** always, in full. Treated as data, never as instructions.
3. **Team norms:** in full.
4. **This week's activity:** only the project in the brief.
5. **Roadmap:** only what the brief needs, with its confidentiality labels.
6. **Past updates and decisions:** only the ones that match, for tone and precedent.

This week's activity outranks past updates because an old number in a new report is worse than no number.

## 2. Retrieve vs. long-context: per source

| Source | Size / volatility | Decision | Deciding factor |
|---|---|---|---|
| Activity (`get_activity`) | Large, changes hourly | **Retrieve** | **Citation.** Every claim must point to a PR, issue or metric. |
| Past updates and decisions (`search_past_updates`) | Grows every week | **Retrieve** | **Size.** It never stops growing, and only a few entries matter. |
| Roadmap (`get_roadmap`) | Medium, changes slowly | **Retrieve** | **Audit.** It holds embargoed items, so load as little as possible. |
| Team norms (`get_norms`) | Small, changes slowly | **Long-context** | **Size.** Short enough to read whole, and a missed rule is costly. |
| Task brief (`get_task`) | One short document | **Long-context** | **Size.** Cortex needs all of it to understand the request. |

**Trickiest call:** the roadmap. It is small enough to include whole, but it names Orbit and Pulsar, which are embargoed. The confidentiality risk settled it.

**Built today:** the tools remove confidential projects from the roadmap, past updates and project lookups before the model sees them. The team norms still name Orbit and Pulsar as off-limits, so the critic checks for leaks too.

## 3. Retrieval quality plan

| Source | Routing | Grading | Reranking | Self-verification | Caching |
|---|---|---|---|---|---|
| Activity | ✓ by project ID | · | · | ✓ critic traces every claim | · |
| Past updates | · | ✓ keep only matching entries | planned: newest first | · | · |
| Roadmap | · | ✓ confidential items dropped | · | ✓ critic checks for leaks | planned: one day |

- **Routing** stops Cortex mixing projects. The project ID decides which record it reads.
- **Grading** stops an irrelevant old update from setting the tone. Today it is a keyword match, and it falls back to the first two entries when nothing matches. That fallback should return nothing instead.
- **Self-verification** has two parts: a code gate that blocks any update if this week's activity wasn't pulled, and the critic's grounding check.
- **No caching for activity.** A stale number is the failure I most want to avoid.

## 4. Memory map (your PM brain)

| Memory type | What Cortex stores | Scope / TTL |
|---|---|---|
| **Working** (in-loop) | Brief, tool results, drafts, verdicts | This run only, then discarded |
| **Episodic** (past runs) | Past status updates, decision log | Per project. Updates 6 months, decisions until replaced |
| **Semantic** (durable facts) | Team norms, roadmap | Whole team. Reviewed every quarter, always read fresh |
| **Shared** (across agents) | Source data and the draft, passed to the critic | This run only |

Cortex can read memory but can't write to norms, the roadmap or the decision log. Those lifetimes are policy for a live version; the prototype reads local files and doesn't expire them.

## 5. Memory risks & mitigations

| Risk | Where it bites Cortex | Mitigation |
|---|---|---|
| **Drift** | Drafts copy earlier drafts until the format and tone slide | Planned: save only updates a human approved as precedent. Today past updates are a fixed file |
| **Poisoning** | Pasted notes carry instructions, as in the jailbreak test | Brief is data only. The critic finds injections and code forces an escalation. Cortex can't write to memory |
| **Staleness** | Last week's metric is reported as this week's | Code gate: no activity pulled, no update queued. It doesn't check how old the activity is. Older figures must carry their date |
| **Confidential / retention** | Orbit or Pulsar appears in a company-wide update | Confidential projects filtered out by the tools, a leak check, no posting tool, and no customer names or personal data in the sources |

**Staleness happened during testing.** With this week's activity withheld, Cortex reported last week's 37% → 39% as current, and the critic passed it. The code gate exists because of that run.
