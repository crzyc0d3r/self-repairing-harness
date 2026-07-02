"""End-to-end demo of a self-repairing agent harness.

The loop: trace -> diagnose -> propose diff -> approve -> patch -> re-run
against the original failing input -> lock the failure as a regression test.
"""
import argparse

from harness import diagnose, regression, repair, sandbox
from harness.tracing import TRACE_DIR

PRODUCTION_INPUTS = [
    {"amount": "1,299.99", "currency": "USD"},  # trips BUG 1 (ValueError)
    {"amount": "50.00"},                        # trips BUG 2 (KeyError)
    {"amount": "12.50", "currency": "EUR"},     # healthy request
]


def approval_gate(auto_approve):
    def approve(diagnosis):
        print("\nProposed fix (nothing is applied without approval):")
        print(diagnosis["diff"])
        if auto_approve:
            print("--auto-approve set: applying.")
            return True
        answer = input("Apply this patch? [y/N] ").strip().lower()
        return answer == "y"
    return approve


def main():
    parser = argparse.ArgumentParser(
        description="Self-repairing agent harness demo.")
    parser.add_argument("--auto-approve", action="store_true",
                        help="Apply proposed patches without prompting.")
    args = parser.parse_args()
    approve = approval_gate(args.auto_approve)

    if regression.SUITE_PATH.exists():
        regression.SUITE_PATH.unlink()  # start the demo from a clean suite
    sandbox.stage_agent()
    print(f"Staged agent copy at {sandbox.ACTIVE} "
          "(the original source stays untouched).")

    for i, order in enumerate(PRODUCTION_INPUTS, start=1):
        run_id = f"prod-{i:03d}"
        print(f"\n=== Incoming request {run_id}: {order}")
        trace = sandbox.run_agent(order, run_id=run_id)
        if trace["status"] == "ok":
            print(f"Agent replied: {trace['output']}")
            continue

        span = diagnose.failing_span(trace)
        print(f"Trace {run_id} FAILED in span '{span['name']}': "
              f"{span['error_type']}: {span['error_message']}")

        diagnosis = diagnose.diagnose(trace, sandbox.ACTIVE)
        if diagnosis is None:
            print("No known repair rule matches; this one stays with a human.")
            continue
        print(f"Diagnosis: {diagnosis['explanation']} "
              f"(agent_app.py line {diagnosis['line']})")

        if not repair.apply_fix(diagnosis, approve):
            print("Patch rejected; the failure stays open.")
            continue

        retry = repair.verify_fix(order, run_id=f"{run_id}-retry")
        if retry["status"] == "ok":
            print(f"Re-run against the original input succeeded: "
                  f"{retry['output']}")
            regression.lock_case(diagnosis["rule"], order)
            print(f"Locked '{diagnosis['rule']}' into the regression suite.")
        else:
            print("Patch did not fix the failure; it stays open for a human.")

    print("\n=== Replaying the full regression suite")
    results = regression.run_suite()
    for name, passed in results:
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    print(f"\nTraces written to {TRACE_DIR}/  |  "
          f"suite at {regression.SUITE_PATH}")


if __name__ == "__main__":
    main()
