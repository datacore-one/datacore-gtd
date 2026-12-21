"""Owner decisions G1, G2 and G7 (2026-09-23), applied to the gtd-a area.

G1  Warn only: the adapter warns (stderr and a `warnings` list in its JSON)
    when a requested transition is not in the DIP-0009 v2.0 table, then
    performs it exactly as before.
G2  DEFERRED→CANCELLED is part of the adapter's spec relation, so it does not
    warn. (The DIP table itself lives in the dips repo and is edited there.)
G7  ledger_project_org watches the flip-time header copy before its first
    write, so a writer that creates the file between the existence check and
    the write is refused instead of silently overwritten.

Lean: DatacoreSpec/GtdState.lean, section 5 (`warn_iff_not_spec`, ...).
"""
from __future__ import annotations

import json
import subprocess
import sys
import uuid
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
    monkeypatch.setenv("DATACORE_ACTOR", "decisions-test")
    return tmp_path


def _org(root: Path, state: str) -> tuple[str, str]:
    space = root / "5-decisions"
    (space / "org").mkdir(parents=True)
    tid = str(uuid.uuid4())
    f = space / "org" / "someday.org"
    f.write_text(f"* {state} A task heading\n:PROPERTIES:\n:ID: {tid}\n:END:\n")
    return str(f), tid


def _run(*args):
    r = subprocess.run([sys.executable, str(ADAPTER), *args], capture_output=True, text=True)
    body = json.loads(r.stdout)
    assert r.returncode == 0 and not body.get("error"), (body, r.stderr)
    return body, r.stderr


# ------------------------------------------------------------------ G1 / G2

@pytest.mark.parametrize("start,target", [
    ("REVIEW", "TODO"), ("REVIEW", "WAITING"),
    ("DEFERRED", "NEXT"), ("DEFERRED", "WAITING"), ("DEFERRED", "REVIEW"),
    ("DEFERRED", "DONE"),
])
def test_update_outside_the_table_warns_and_still_transitions(env, start, target):
    org, tid = _org(env, start)
    body, err = _run("update", "--file", org, "--id", tid, "--state", target)
    assert body["observed"]["STATE"] == target            # performed as before
    assert any(f"{start}→{target}" in w for w in body.get("warnings", [])), body
    assert "DIP-0009" in err and f"{start}→{target}" in err, err


def test_complete_from_deferred_warns_and_still_completes(env):
    org, tid = _org(env, "DEFERRED")
    body, err = _run("complete", "--file", org, "--id", tid)
    assert body["observed"]["STATE"] == "DONE"
    assert any("DEFERRED→DONE" in w for w in body.get("warnings", [])), body
    assert "DEFERRED→DONE" in err


@pytest.mark.parametrize("start,target", [
    ("TODO", "NEXT"), ("NEXT", "WAITING"), ("WAITING", "REVIEW"),
    ("REVIEW", "NEXT"), ("REVIEW", "DONE"), ("DEFERRED", "TODO"),
    ("DEFERRED", "CANCELLED"),                               # G2
])
def test_update_inside_the_table_is_silent(env, start, target):
    org, tid = _org(env, start)
    body, err = _run("update", "--file", org, "--id", tid, "--state", target)
    assert body["observed"]["STATE"] == target
    assert not body.get("warnings"), body
    assert "DIP-0009" not in err


def test_the_adapter_spec_relation_is_the_v2_table_plus_g2():
    import org_workspace_adapter as a
    assert a.dip0009_allows("DEFERRED", "CANCELLED")        # G2
    assert not a.dip0009_allows("DEFERRED", "DONE")
    assert not a.dip0009_allows("REVIEW", "TODO")
    assert not a.dip0009_allows("TODO", "QUEUED")           # retired keyword
    assert not a.dip0009_allows("DONE", "TODO")             # terminal
    # 23 v2.0 moves + DEFERRED→CANCELLED
    assert sum(len(v) for v in a.DIP0009_V2_TRANSITIONS.values()) == 24
