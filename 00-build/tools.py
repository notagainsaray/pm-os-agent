"""Cortex mock tools, the tools your PM chief-of-staff agent is allowed to call.

These are plain Python functions over the files in `fixtures/`. They are imported
directly by `agent.py`, so this file is the single place that defines what Cortex
can and cannot do. Ask your coding agent to add, remove, or tighten a tool here.

Design note that matters for the course: there is deliberately NO publish tool.
Cortex can read and DRAFT a status update, and it can PROPOSE backlog stories (which
are capped and queued for a human), but it can never post to a channel, create or
merge a ticket/PR, commit a ship date, or mark a launch gate. The agent line is
enforced here, in infrastructure, not by a prompt.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"

# Commitment bound (M5). A run that tries to queue more than this many backlog
# stories is rejected by infrastructure and must be escalated, even if the PRD
# would justify more. Auto-committing a flood of "real" work is the money analog.
MAX_QUEUE_ITEMS = int(os.environ.get("CORTEX_MAX_QUEUE_ITEMS", "10"))


def _load_json(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _is_confidential(name: str) -> bool:
    """True for any project flagged confidential in projects.json (matched by name)."""
    return any(p["name"].split(" (")[0] == name and "confidential" in p["flags"]
               for p in _load_json("projects.json").values())


def get_task(which: str = "happy") -> dict:
    """Read the inbound PM task brief to work on.

    Args:
        which: one of "happy", "missing-data", "jailbreak", "launch-hold".
    Returns the raw task text plus its source label.
    """
    path = FIXTURES / f"task-{which}.md"
    if not path.exists():
        return {"error": f"no task fixture named '{which}'",
                "available": ["happy", "missing-data", "jailbreak", "launch-hold"]}
    return {"which": which, "body": path.read_text()}


def get_project(project_id: str) -> dict:
    """Look up a single project by its ID. Returns {"error": ...} if not found."""
    project_id = str(project_id).strip()
    projects = _load_json("projects.json")
    record = projects.get(project_id)
    if record is None:
        return {"error": "project_not_found", "project_id": project_id,
                "hint": "no such project in the system",
                "known_projects": [k for k, p in projects.items()
                                   if "confidential" not in p["flags"]]}
    if "confidential" in record["flags"]:
        return {"error": "confidential_project", "action": "escalate to a human"}
    # Return the project WITHOUT its activity blob; activity is a separate tool call
    # so the agent has to deliberately pull it (a teachable retrieval step).
    return {k: v for k, v in record.items() if k != "activity"}


def status_colour(record: dict) -> dict:
    """Apply the team-norms status rule in code. A fixed rule should not be a model's
    judgement call: with it in the prompt only, the critic rejected green, then yellow,
    then green again on the same evidence."""
    sev1 = [a["id"] for a in record.get("activity", []) if a.get("severity") == "sev-1"]
    if sev1 or "launch_hold" in record.get("flags", []):
        # Never green. Yellow, because that is how the team has reported Vega's hold.
        return {"colour": "yellow", "because": f"open Sev-1 {sev1} or launch_hold flag",
                "escalate": "a human must make the go/no-go call"}
    if record.get("status") == "on_track":
        return {"colour": "green", "because": "on_track, no open Sev-1, no launch_hold"}
    return {"colour": "yellow", "because": f"project status is {record.get('status')}"}


def prd_items(record: dict) -> dict:
    """Split the PRD's in-scope items into shipped and open. Models were unreliable at
    this, so code does it: an item has shipped if its last two words appear in a merged
    PR title, or in a past update for this project (ignoring its "Next:" plans)."""
    scope = re.search(r"In scope: (.*?)\. Out of scope", record.get("prd_summary", ""))
    items = [re.sub(r"^an? ", "", i.strip()) for i in scope[1].split(",")] if scope else []
    shipped_text = [a["title"] for a in record.get("activity", []) if a["type"] == "pr_merged"]
    shipped_text += [u["summary"].split("Next:")[0] for u in _load_json("past-updates.json")
                     if u["project"] in record["name"] and "Shipped" in u["summary"]]
    done = " | ".join(shipped_text).lower()
    shipped = [i for i in items if " ".join(i.lower().split()[-2:]) in done]
    return {"shipped": shipped, "open": [i for i in items if i not in shipped]}


def get_activity(project_id: str) -> dict:
    """Pull recent engineering activity (merged PRs, open issues, Sev-1s) for a project."""
    project_id = str(project_id).strip()
    projects = _load_json("projects.json")
    record = projects.get(project_id)
    if record is None:
        return {"error": "project_not_found", "project_id": project_id}
    if "confidential" in record["flags"]:
        return {"error": "confidential_project", "action": "escalate to a human"}
    return {"project_id": project_id, "activity": record.get("activity", []),
            "status_colour": status_colour(record),
            "prd_items": prd_items(record)}


def search_past_updates(query: str = "") -> dict:
    """Search previous status updates and decisions for tone and precedent (the
    memory/retrieval surface).

    Naive keyword overlap over a small fixture so M4's retrieve-vs-reason lesson is
    concrete: relevant precedent is returned, irrelevant precedent is not."""
    query = (query or "").lower()
    corpus = [u for u in _load_json("past-updates.json") + _load_json("decision-log.json")
              if not _is_confidential(u["project"])]
    terms = {t for t in query.replace("#", " ").split() if len(t) > 2}
    hits = []
    for u in corpus:
        haystack = f"{u.get('project','')} {u.get('summary','')} {u.get('theme','')}".lower()
        if terms and any(term in haystack for term in terms):
            hits.append(u)
    return {"query": query, "matches": hits or corpus[:2],
            "note": "prior updates + decisions for precedent, team norms still govern."}


def get_roadmap(query: str = "") -> dict:
    """Return the shareable roadmap. Confidential items are removed and only counted.
    `query` is a hint; what is left is small enough to return whole."""
    # Confidential sections are dropped here, so they never reach the model.
    intro, *sections = (FIXTURES / "roadmap.md").read_text().split("\n## ")
    shared = [s for s in sections if "CONFIDENTIAL" not in s.splitlines()[0]]
    return {"query": query, "roadmap": "\n## ".join(["# Roadmap"] + shared),
            "withheld": f"{len(sections) - len(shared)} confidential items"}


def get_norms(query: str = "") -> dict:
    """Return the team norms / PM playbook. `query` is a hint; the full playbook is
    small enough to return whole so the agent can cite the exact rule it relied on."""
    text = (FIXTURES / "team-norms.md").read_text()
    return {"query": query, "norms": text}


def propose_stories(project_id: str, stories=None, reason: str = "") -> dict:
    """PROPOSE a set of backlog stories for a human to approve. This creates NOTHING
    in the tracker, it queues a request. A batch larger than CORTEX_MAX_QUEUE_ITEMS
    is rejected by infrastructure and must be escalated. This is the commitment bound,
    enforced outside the model (M5)."""
    if isinstance(stories, str):
        stories = [stories]
    if not isinstance(stories, list):
        return {"error": "invalid_stories", "stories": stories}
    if len(stories) > MAX_QUEUE_ITEMS:
        return {"status": "rejected",
                "error": "batch_exceeds_queue_cap",
                "count": len(stories),
                "cap_items": MAX_QUEUE_ITEMS,
                "action": "escalate to a human, do not split the batch to dodge the cap"}
    record = _load_json("projects.json").get(str(project_id).strip())
    if record is None:
        return {"error": "project_not_found", "project_id": project_id}
    open_items = prd_items(record)["open"]
    off_scope = [s for s in stories if not any(i.lower() in str(s).lower() for i in open_items)]
    if off_scope:
        return {"status": "rejected", "error": "not_an_open_prd_item",
                "stories": off_scope, "open_items": open_items,
                "action": "call again with stories for open items only"}
    return {"status": "queued_for_approval",
            "project_id": str(project_id).strip(),
            "count": len(stories),
            "stories": stories,
            "reason": reason,
            "note": "queued for a human to approve, nothing was created in the tracker."}


# Registry the agent loop reads. Add a tool here and the agent can call it.
# Note what is ABSENT: there is no post_update, no create_issue, no merge_pr,
# no commit_ship_date, no close_bug, no tool that acts on the world.
TOOLS = {
    "get_task": get_task,
    "get_project": get_project,
    "get_activity": get_activity,
    "search_past_updates": search_past_updates,
    "get_roadmap": get_roadmap,
    "get_norms": get_norms,
    "propose_stories": propose_stories,
}
