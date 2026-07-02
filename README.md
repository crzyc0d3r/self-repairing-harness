# self-repairing-harness

Most observability stacks show you exactly *what* an agent did — every span,
every latency, every token — and nothing about how to fix it. This repo is a
minimal, runnable model of the alternative: a harness where the debugging
loop itself is automated.

```
trace → diagnose → propose diff → approve → patch → re-run original input → lock as regression test
```

A toy order-support "agent" ships with two planted production bugs (a
`ValueError` on amounts like `"1,299.99"` and a `KeyError` on orders missing
a currency field). The harness traces every run, matches failures against a
repair-rule library, proposes a unified diff, applies it only after approval,
verifies the fix against the exact failing input, and locks the failure into
a persistent regression suite. Each cycle, the harness gets harder to break.

The architecture mirrors the loop popularized by
[Opik](https://github.com/comet-ml/opik) (tracing, a trace-aware fixer,
plain-assertion test suites, and an agent sandbox). Here every layer is a
small, dependency-free stand-in so you can read the whole mechanism in a few
minutes: the diagnoser is a rule table where a real system would put an LLM
coding agent, and the "assertion" is simply *the agent completes on the input
that used to kill it*.

## Code map

| File | Responsibility |
| --- | --- |
| `run_demo.py` | Orchestrates the full loop over three incoming requests; owns the approval gate. |
| `src_agent/agent_app.py` | The toy agent (three tool steps) with the two planted bugs. Never modified in place. |
| `harness/tracing.py` | Layer 1 — span-based tracer; writes one JSON trace per run to `data/traces/`. |
| `harness/diagnose.py` | Layer 2 — matches a failing span's error signature to a repair rule and proposes a unified diff. |
| `harness/repair.py` | Applies an approved patch and re-runs the agent against the original failing input. |
| `harness/regression.py` | Layer 3 — persistent suite (`data/regression_suite.json`) that grows from repaired failures and replays them all. |
| `harness/sandbox.py` | Layer 4 — stages a working copy of the agent under `data/build/` and runs it end-to-end, fully traced. |

## Architecture

```mermaid
flowchart TD
    IN[Incoming request] --> SB[Sandbox<br/>runs staged agent copy]
    SB --> TR[(data/traces/*.json)]
    TR -->|failing trace| DG[Diagnoser<br/>error signature → root cause]
    DG -->|unified diff| AP{Approval gate}
    AP -->|approved| RP[Repair<br/>patch data/build/agent_app.py]
    AP -->|rejected| OPEN[Failure stays open]
    RP --> VR[Verify: re-run the exact<br/>failing input in the sandbox]
    VR -->|passes| RG[(data/regression_suite.json<br/>failure locked as test)]
    VR -->|still fails| OPEN
    RG --> RS[Replay full suite<br/>harness harder to break]
```

## Run it

```bash
python run_demo.py                 # interactive: you approve each diff
python run_demo.py --auto-approve  # hands-off end-to-end run
```

No third-party packages are needed (standard library only). Expected output:
request 1 fails, gets diagnosed, patched, verified, and locked; request 2
does the same for the second bug; request 3 was always healthy; the final
regression replay shows both locked failures passing.

Artifacts land under `data/` (gitignored): per-run traces, the staged and
patched agent copy, and the growing regression suite. The pristine agent
source under `src_agent/` is never touched, so every run of the demo starts
from the same broken agent.
