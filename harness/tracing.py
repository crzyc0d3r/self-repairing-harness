"""Minimal span-based tracing for the toy agent.

Every tool call becomes a span recording its name, inputs, output or error,
and latency. A finished run is written to ``data/traces/<run_id>.json`` so
later layers (diagnosis, verification, regression) can replay the exact
failing input.
"""
import functools
import json
import time
import traceback
from pathlib import Path

TRACE_DIR = Path("data") / "traces"


class Tracer:
    """Collects spans for one agent run and writes them to disk as a trace."""

    def __init__(self):
        self.spans = []

    def span(self, func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            record = {"name": func.__name__,
                      "args": repr(args),
                      "kwargs": repr(kwargs)}
            start = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                record.update(status="ok", output=repr(result))
                return result
            except Exception as exc:
                record.update(
                    status="error",
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    stack=traceback.format_exc(),
                )
                raise
            finally:
                record["latency_ms"] = round(
                    (time.perf_counter() - start) * 1000, 3)
                self.spans.append(record)
        return wrapper

    def save(self, run_id, input_payload, status):
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        trace = {"run_id": run_id, "input": input_payload,
                 "status": status, "spans": self.spans}
        path = TRACE_DIR / f"{run_id}.json"
        path.write_text(json.dumps(trace, indent=2), encoding="utf-8")
        return trace
