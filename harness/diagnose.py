"""Turn a failing trace into a root cause and a proposed source diff.

This is a deterministic stand-in for a trace-aware coding agent: it matches
the failing span's error signature against a small library of known failure
modes, finds the responsible line in the agent source, and proposes a unified
diff. Swapping the rule table for an LLM call is the obvious upgrade path;
the surrounding loop stays identical. Nothing is applied without approval
(see repair.py).
"""
import difflib
import re

REPAIR_RULES = [
    {
        "name": "thousands-separator-crash",
        "match": {"error_type": "ValueError",
                  "message_pattern": r"could not convert string to float"},
        "find": "return float(text)",
        "replace": 'return float(text.replace(",", ""))',
        "explanation": ("parse_amount() calls float() on raw user input; "
                        "strip thousands separators first."),
    },
    {
        "name": "missing-currency-field",
        "match": {"error_type": "KeyError", "message_pattern": r"currency"},
        "find": 'return order["currency"]',
        "replace": 'return order.get("currency", "USD")',
        "explanation": ("lookup_currency() assumes the field always exists; "
                        "fall back to a sensible default."),
    },
]


def failing_span(trace):
    """Return the first span that errored, or None for a healthy trace."""
    for span in trace["spans"]:
        if span["status"] == "error":
            return span
    return None


def diagnose(trace, source_path):
    """Match the failure signature and propose a patch, or return None."""
    span = failing_span(trace)
    if span is None:
        return None
    source = source_path.read_text(encoding="utf-8")
    for rule in REPAIR_RULES:
        if span["error_type"] != rule["match"]["error_type"]:
            continue
        if not re.search(rule["match"]["message_pattern"],
                         span["error_message"]):
            continue
        if rule["find"] not in source:
            continue
        patched = source.replace(rule["find"], rule["replace"], 1)
        diff = "".join(difflib.unified_diff(
            source.splitlines(keepends=True),
            patched.splitlines(keepends=True),
            fromfile="agent_app.py (current)",
            tofile="agent_app.py (proposed)",
        ))
        line_no = source[: source.index(rule["find"])].count("\n") + 1
        return {
            "rule": rule["name"],
            "failing_span": span["name"],
            "line": line_no,
            "explanation": rule["explanation"],
            "patched_source": patched,
            "diff": diff,
        }
    return None
