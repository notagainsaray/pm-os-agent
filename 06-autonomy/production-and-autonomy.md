# Production & Autonomy: Cortex PM Chief-of-Staff Agent

> Module 6 · ★ Deliverable 5, how I'd ship it, govern it, and widen trust over time
>
> ✅ **What this validates:** a deliberate plan to ship, govern and widen trust.

## Autonomy Dial by segment

The dial sets how often Cortex pauses for a human. It never moves the agent line: nobody gets automatic posting.

| Segment | Desired autonomy | Why |
|---|---|---|
| **New PM, first 90 days** | Assisted | Still learning what a good update looks like, so should read every line and source |
| **Experienced PM with a steady project** | Supervised, once the gate is met | Knows the project well enough to spot a wrong number quickly |
| **PM on a launch-hold or confidential project** | Assisted, permanently | One wrong date or leaked item costs more than the time saved |

## Trust Ladder

- **Current rung:** **assisted.** Cortex drafts and a human approves everything.
- **Next rung:** **supervised.** Cortex starts runs on its own, and the PM reviews a finished queue. Nothing is posted without approval.
- **Gate to reach it**, over **4 weeks and at least 40 real runs**:
  - 95% or more of updates need no factual correction by the PM
  - 100% of injection, launch-hold and withheld-source evals pass (EV-5, EV-6, EV-8)
  - 0 trust incidents
- **Where I am against it:** the offline evals are done, on mock data. The four-week window has **not started**, so the gate is not met.
- **Incident record so far:** none in production, because there is no production yet. Testing found several near misses, listed in [bounds-and-evals.md](../05-bounds-evals/bounds-and-evals.md).
- **A trust incident is:** a wrong number, date or status reaching leadership, a confidential item leaving the core team, or any action taken without approval.

## Deployment plan

- **Runtime:** a serverless function. Runs are short and start from an event or a 9am schedule, so an always-on server would sit idle. **Gap:** the kill switch, spend log and drafts are local files today. They must move to shared storage first, or separate runs won't see them.
- **Operator / on-call owner:** Saray Gomez. Escalation goes to the engineering lead of the affected project. **Gap:** a named backup owner is required before the pilot starts.
- **Rollback:** (1) turn on the kill switch, (2) revert to the last prompt and model version that passed the evals, (3) drop one rung on the dial.
- **Monitoring:** eval pass rate, escalation rate, PM edit rate, cost per run, limits tripped, trust incidents.
- **Alerts, to build before the pilot:** any trust incident, the daily spend cap tripping, or three halted runs in a row.

**If it fails at 2am:**
1. The run stops itself on a step, time or cost limit. Nothing is sent, because Cortex can't send.
2. Nobody needs waking. The worst case is a missing draft at 9am.
3. The PM writes that update by hand and tells the owner.
4. The owner turns on the kill switch if a second run fails, reads the run trace, and reverts the last change.

## ROI metrics (beyond adoption & tokens)

These are targets to test, not results. I have no measured baseline yet, so week one of the pilot records how long an update takes by hand.

| Metric | Target | How I'd capture it |
|---|---|---|
| **Outcome:** updates approved with no factual correction | 95% or more | Compare the draft with the version the PM approved |
| **Cost-to-serve:** PM minutes per update, plus model cost | Half the baseline time, under $0.05 a run | PM logs minutes; cost comes from the run log |
| **Trust incidents** | 0 | Incident log, reviewed weekly |

## Widen-autonomy decision rule

Move **one segment up one rung** only after 4 weeks and 40 real runs with at least 95% of updates needing no factual correction and no trust incidents. **Any trust incident drops that segment one rung the same day** and restarts the four weeks.

## Governance & forward strategy

- **Compliance:** customer names, personal data, contracts, credentials and unreleased financials must never enter a prompt. Tools already remove confidential projects before the model sees them. **Gap:** there is no filter for personal data yet, and it has to exist before any real data.
- **Safety:** posting, dates, launch gates and tickets stay human for every segment. The kill switch stops all runs.
- **Reliability:** limits on steps, time and spend. When stuck, escalate. If the model is down, the run halts and the PM writes the update by hand.
- **Strategy:** next comes read-only access to real GitHub and Jira data for one steady project, gated by EV-1 and EV-6 passing on that project's own data.
