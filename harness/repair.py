"""Apply an approved fix, then verify it against the original failing input.

The two invariants: nothing changes without explicit approval, and every
applied patch is immediately re-run against the exact input from the failing
trace so the fix is verified on the failure that motivated it.
"""
from . import sandbox


def apply_fix(diagnosis, approve):
    """Ask the approval gate; write the patched source only on a yes."""
    if not approve(diagnosis):
        return False
    sandbox.ACTIVE.write_text(diagnosis["patched_source"], encoding="utf-8")
    return True


def verify_fix(original_input, run_id):
    """Re-run the agent in the sandbox against the original failing input."""
    return sandbox.run_agent(original_input, run_id=run_id)
