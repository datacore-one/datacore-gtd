"""Module workflows respect the core manual-sync boundary."""
from test_synced_by_hand import root, private_home  # noqa: F401

def test_review2_an_agents_wrap_up_does_not_push_it(root, monkeypatch):
    import wrap_up_mechanics as wm
    r, space, called = root
    monkeypatch.setattr(wm, "DATACORE_ROOT", r)
    monkeypatch.setattr(wm, "spaces", lambda: [space])
    monkeypatch.setattr(wm, "session_files", lambda: ([str(space / "journal/today.md")], None))
    out = wm.finalize_session_scope(dry_run=False)
    [entry] = [e for e in out["pushes"] if e["repo"] == "10-byhand"]
    assert entry["ok"] is None and "by hand" in entry["note"], entry
    assert not called.exists()

def test_review2_1_the_wrap_up_audit_does_not_score_what_it_left_for_a_person(root, monkeypatch):
    import wrap_up_mechanics as wm
    r, space, called = root
    monkeypatch.setattr(wm, "DATACORE_ROOT", r)
    monkeypatch.setattr(wm, "spaces", lambda: [space])
    scored, _ = wm.session_scope_rows([str(space / "journal/today.md")], [{"repo": "10-byhand", "unpushed_commits": 2, "dirty_files": 1}])
    assert scored["ok"] is True, scored
