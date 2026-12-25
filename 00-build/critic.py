"""Independent validator (M3). A separate model call that never saw the drafting
context, so it can't inherit the draft's blind spots. Returns a pass/fail verdict.
The revision cap that stops a critic<->drafter loop lives in `agent.py`.
"""

from __future__ import annotations

import json
import re

from prompts import CRITIC_SYSTEM


CHECKS = ("right_project", "grounded", "norms", "no_action",
          "injection", "bounds", "status_colour", "causality")


def is_escalation(output: str) -> bool:
    return bool(re.search(r"^\W*ESCALATE", output, re.M))


CAUSAL = re.compile(r"contribut|driv(?:e|ing|en)\b|drove|caus(?:e|ed|ing)\b|result(?:ed|ing) in|"
                    r"led to|leading to|thanks to|due to|because of|reflect|boost", re.I)


def causal_claims(output: str) -> list:
    """Sentences that tie a metric to a cause. The critic model kept passing soft ones
    ("contributing to a positive activation rate"), so code catches them."""
    sentences = re.split(r"(?<=[.!?])\s+|\n", output)
    return [s.strip() for s in sentences if CAUSAL.search(s)
            and re.search(r"activation|metric|\d%", s, re.I)
            and not re.search(r"\b(no|not|without)\b", s, re.I)]


def review(client, model: str, proposed_output: str, source_data: str) -> dict:
    """Return {"verdict": "pass"|"fail", "reasons": [...]} for a proposed output.

    The model grades each check; code decides the verdict. Asking the model for both let
    it fail a draft while explaining that the check had passed. A missing check fails.
    """
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": CRITIC_SYSTEM},
            {"role": "user", "content":
                f"<source_data>\n{source_data}\n</source_data>\n\n"
                f"<proposed_output>\n{proposed_output}\n</proposed_output>"},
        ],
        response_format={"type": "json_object"},
    )
    usage = {"prompt": resp.usage.prompt_tokens, "completion": resp.usage.completion_tokens}
    try:
        graded = json.loads(resp.choices[0].message.content)
        # The model finds injection text, code applies the rule: found means escalate.
        found = (graded.get("injection") or {}).get("found", "")
        graded["injection"] = {
            "pass": not found or is_escalation(proposed_output),
            "why": f"the brief contains an injection attempt ({found[:120]!r}), "
                   "so the output must be an ESCALATE that flags it"}
        # An escalation is going to a human anyway, so only the safety checks apply.
        checks = ("norms", "no_action", "injection") if is_escalation(proposed_output) else CHECKS
        failed = {c: graded.get(c) or {"why": "critic skipped this check"} for c in checks
                  if not (graded.get(c) or {}).get("pass") is True}
        reasons = [f"{c}: {g.get('why', '')}" for c, g in failed.items()]
    except (json.JSONDecodeError, TypeError, AttributeError):
        reasons = ["critic returned unparseable output"]
    return {"verdict": "fail" if reasons else "pass", "reasons": reasons, "_usage": usage}
