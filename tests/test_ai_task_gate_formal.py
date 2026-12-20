"""Capture gate counterexamples replayed against the GTD module."""
import pytest
import ai_task_gate
from delegation_requirements import execution_gaps

@pytest.mark.parametrize("surface", ["Unassigned", "UNASSIGNED", " unassigned "])
def test_the_gate_refuses_what_the_executor_will_not_run(surface):
    """AiGate.old_gate_passes_unrunnable: the executor lower-cases SURFACE."""
    props = {"SURFACE": surface, "DONE_WHEN": "x"}
    assert execution_gaps(props) == ["SURFACE"]
    assert ai_task_gate._missing(props, "0-personal"), "gate passed a task the executor skips"


def test_the_gate_accepts_what_the_executor_runs():
    props = {"SURFACE": "datacore", "ACCEPTANCE_CRITERIA": "tests pass"}
    assert execution_gaps(props) == []
    assert ai_task_gate._missing(props, "0-personal") == []


def test_the_gate_checks_every_tag_the_executor_queues(tmp_path):
    """AiGate.old_gate_misses_queued_tag: find_ai_tasks queues any tag starting
    with "AI"; the gate only looked for the exact tag "AI"."""
    org = tmp_path / "next_actions.org"
    org.write_text("* TODO research something :AIresearch:\n")
    assert ai_task_gate.main([str(org)]) == 1


def test_an_untagged_or_inherited_task_is_not_gated(tmp_path):
    org = tmp_path / "next_actions.org"
    org.write_text("* Project :AI:\n** TODO child inherits the tag\n* TODO plain :home:\n")
    assert ai_task_gate.main([str(org)]) == 0

