"""Run the (possibly patched) agent end-to-end in isolation and trace it.

The sandbox owns the working copy of the agent source. It stages a pristine
copy at startup, always loads that file fresh (so a patch takes effect on the
very next run), and produces a complete trace for every run — including
verification re-runs and regression replays.
"""
import importlib.util
import shutil
import uuid
from pathlib import Path

from .tracing import Tracer

SOURCE = Path("src_agent") / "agent_app.py"
BUILD_DIR = Path("data") / "build"
ACTIVE = BUILD_DIR / "agent_app.py"


def stage_agent():
    """Copy the pristine agent source into the working build directory."""
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE, ACTIVE)
    return ACTIVE


def load_agent():
    """Import the active agent source fresh, never from a stale module cache."""
    name = f"agent_app_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(name, ACTIVE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_agent(order, run_id=None):
    """One fully traced agent run; returns the trace dict (plus output)."""
    run_id = run_id or f"run-{uuid.uuid4().hex[:8]}"
    tracer = Tracer()
    agent = load_agent()
    try:
        output = agent.run(order, tracer)
        status = "ok"
    except Exception:
        output, status = None, "error"
    trace = tracer.save(run_id, order, status)
    trace["output"] = output
    return trace
