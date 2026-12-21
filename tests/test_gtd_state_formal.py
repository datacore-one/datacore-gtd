"""Findings from the Lean model DatacoreSpec/GtdState.lean, replayed against the real code.

Each test pins one counterexample the model found in the pre-fix code. The
ledger is folded FROM DISK; nothing trusts the adapter's own return value.

(1 and 2, the adapter's mirror of authored-file changes into the old ledger,
went with the old ledger: in a space on the task ledger an authored file such
as inbox.org stays text.)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

LIB = Path(__file__).resolve().parent.parent
ADAPTER = LIB / "org_workspace_adapter.py"
sys.path.insert(0, str(LIB))


@pytest.fixture
def env(tmp_path, monkeypatch):
    state = (tmp_path / "runtime-state").resolve()
    state.mkdir(mode=0o700)
    monkeypatch.setenv("DATACORE_STATE", str(state))
    monkeypatch.setenv("DATACORE_ACTOR", "formal-test")
    return tmp_path


def _space(root: Path, phase: int | None = None) -> Path:
    space = root / "5-formal"
    (space / ".datacore" / "events").mkdir(parents=True)
    (space / "org").mkdir()
    if phase is not None:
        (space / ".datacore" / "ledger-phase").write_text(f"{phase}\n")
    (space / "org" / "inbox.org").write_text("#+TITLE: Inbox\n")
    return space


def _run(*args):
    r = subprocess.run([sys.executable, str(ADAPTER), *args], capture_output=True, text=True)
    body = json.loads(r.stdout)
    assert not (isinstance(body, dict) and body.get("error")), body
    return body


def _add(org: str, heading: str, scheduled: str | None = None) -> str:
    extra = ["--scheduled", scheduled] if scheduled else []
    return _run("add", "--file", org, "--allow-any-file", "--heading", heading, *extra)["id"]


def _make_repeater(org: str, tid_date: str = "2026-09-21") -> None:
    p = Path(org)
    text = re.sub(rf"(SCHEDULED: <{tid_date} \w+)>", r"\1 +1w>", p.read_text())
    assert "+1w>" in text
    p.write_text(text)


# ---------------------------------------------------------------- adapter

def test_complete_without_an_id_emits_no_event(env):
    space = _space(env, 1)
    habits = space / "org" / "habits.org"
    habits.write_text("* TODO Take B12\n  SCHEDULED: <2026-09-21 Mon .+1d>\n")
    _run("complete", "--file", str(habits), "--title", "Take B12")
    lines = [ln for f in (space / ".datacore" / "events").glob("*.jsonl")
             for ln in f.read_text().splitlines() if ln.strip()]
    assert not [ln for ln in lines if json.loads(ln).get("payload", {}).get("id") is None]
