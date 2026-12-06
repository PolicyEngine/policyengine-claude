"""Parse and validate the output of the inclusion decision prompt.

Use in the sprint pipeline after each model call:

    python validate_decision.py model_output.txt        # exit 0 = valid, 1 = problems

If the output is invalid, call the model once more with the same prompt. If the second
output is also invalid, record the paper as "needs human review".
"""

import json
import re
import sys

VALID_DECISIONS = {"INCLUDE", "CONDITIONAL", "EXCLUDE"}
VALID_TYPES = {
    "HOUSEHOLD_RULES",
    "STATIC_MICROSIM",
    "CURRENT_LAW_UPDATE",
    "BEHAVIORAL_SENSITIVITY",
    "COMPUTED_INPUT_CHECK",
}
VALID_TOOLS = {"TAXSIM", "PolicyEngine", "own_microsim", "other_model", "none", "unclear"}
VALID_ACCESS = {"public", "tool_only", "none", "unclear"}
VALID_COVERAGE = {"feasible_now", "blocked_years", "blocked_program", "not_auditable"}


def extract_json(text: str) -> dict:
    """Return the first complete JSON object in the text (ignores any trailing text)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fenced:
        try:
            return json.loads(fenced.group(1))
        except json.JSONDecodeError:
            pass
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON object in the output")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    return obj


def validate(out: dict) -> list[str]:
    """Return a list of problems; an empty list means the decision is valid."""
    problems = []
    if out.get("decision") not in VALID_DECISIONS:
        problems.append(f"bad decision {out.get('decision')!r}")
    if out.get("simulation_tool") not in VALID_TOOLS:
        problems.append(f"bad simulation_tool {out.get('simulation_tool')!r}")
    # Optional for decisions written before the field existed.
    if "replication_access" in out and out["replication_access"] not in VALID_ACCESS:
        problems.append(f"bad replication_access {out['replication_access']!r}")
    if out.get("confidence") not in {"high", "medium", "low"}:
        problems.append("bad confidence")
    claims = out.get("claims")
    if not isinstance(claims, list) or not 1 <= len(claims) <= 5:
        problems.append("claims must be a list of 1-5")
        claims = []
    for c in claims:
        if c.get("coverage") not in VALID_COVERAGE:
            problems.append(f"bad coverage {c.get('coverage')!r}")
        bad = set(c.get("audit_types") or []) - VALID_TYPES
        if bad:
            problems.append(f"bad audit types {sorted(bad)}")
        if c.get("coverage") == "not_auditable" and c.get("audit_types"):
            problems.append("not_auditable claim has audit types")
        if c.get("coverage") in {"feasible_now", "blocked_years", "blocked_program"} and not c.get("audit_types"):
            problems.append("auditable claim has no audit type")
    cov = {c.get("coverage") for c in claims}
    d = out.get("decision")
    if d == "INCLUDE" and "feasible_now" not in cov:
        problems.append("INCLUDE without a feasible_now claim")
    if d == "CONDITIONAL" and ("feasible_now" in cov or not cov & {"blocked_years", "blocked_program"}):
        problems.append("CONDITIONAL inconsistent with claim coverage")
    if d == "EXCLUDE" and cov - {"not_auditable"}:
        problems.append("EXCLUDE but some claim is auditable")
    if d == "EXCLUDE" and out.get("audit_plan"):
        problems.append("EXCLUDE with non-empty audit_plan")
    if d == "CONDITIONAL" and not out.get("unblock_requirements"):
        problems.append("CONDITIONAL without unblock_requirements")
    return problems


if __name__ == "__main__":
    text = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
    try:
        decision = extract_json(text)
    except Exception as e:  # noqa: BLE001
        print(f"INVALID: cannot parse JSON ({e})")
        sys.exit(1)
    issues = validate(decision)
    if issues:
        print("INVALID: " + "; ".join(issues))
        sys.exit(1)
    print(f"VALID: {decision['decision']} ({decision['confidence']})")
