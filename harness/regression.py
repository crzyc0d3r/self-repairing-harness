"""Every repaired failure is locked into a growing regression suite.

The suite grows from real failures rather than a hand-labeled dataset: each
debugged trace becomes a replayable test case, so every cycle the harness
gets harder to break.
"""
import json
from pathlib import Path

from . import sandbox

SUITE_PATH = Path("data") / "regression_suite.json"


def load_suite():
    if SUITE_PATH.exists():
        return json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    return []


def lock_case(name, input_payload):
    """Append a repaired failure to the persistent suite."""
    suite = load_suite()
    suite.append({"name": name, "input": input_payload})
    SUITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUITE_PATH.write_text(json.dumps(suite, indent=2), encoding="utf-8")


def run_suite():
    """Replay every locked failure; a case passes if the agent completes."""
    results = []
    for case in load_suite():
        trace = sandbox.run_agent(case["input"],
                                  run_id=f"regression-{case['name']}")
        results.append((case["name"], trace["status"] == "ok"))
    return results
