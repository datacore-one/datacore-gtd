"""Date-cluster defects found by the Lean model (DatacoreSpec/Dates.lean).

Each test replays a counterexample the model produced against the real code.
See specs/datacore-lean/findings/dates.md.
"""
from datetime import date

import date_utils
import validate_org_dates

# All weekdays below were computed with datetime, never typed from memory:
# 2026-09-24 Thu, 2026-09-23 Wed, 2026-09-28 Mon.


# --- date_utils.fix_day_names / find_mismatches ------------------------------


def test_fix_day_names_leaves_prose_alone():
    text = "2026-09-24 Monitor the queue\n2026-09-24 Monday\n2026-09-24 Sunset\n"
    assert date_utils.fix_day_names(text) == (text, 0)


def test_find_mismatches_does_not_block_prose():
    # find_mismatches drives the PreToolUse hook that BLOCKS a write.
    assert date_utils.find_mismatches("2026-09-24 Monitor the queue") == []


def test_fix_day_names_still_fixes_stamps():
    fixed, n = date_utils.fix_day_names("<2026-09-24 Mon> and 2026-09-24 Mon.")
    assert (fixed, n) == ("<2026-09-24 Thu> and 2026-09-24 Thu.", 2)


def test_fix_day_names_never_joins_lines():
    text = "Due 2026-09-24\nSat with Bob\n"
    assert date_utils.fix_day_names(text) == (text, 0)


def test_fix_day_names_is_idempotent():
    text = "<2026-09-24 Mon>\t2026-09-24  Fri, 2026-09-24 Monitor 2026-13-40 Sun\n"
    once, _ = date_utils.fix_day_names(text)
    assert date_utils.fix_day_names(once) == (once, 0)


# --- date_utils.parse_relative ------------------------------------------------


def test_next_month_is_a_calendar_month_not_next_monday():
    assert date_utils.parse_relative("next month", date(2026, 9, 23)) == date(2026, 10, 23)
    assert date_utils.parse_relative("last month", date(2026, 9, 23)) == date(2026, 8, 23)


def test_month_clamps_to_month_end():
    assert date_utils.parse_relative("next month", date(2026, 1, 31)) == date(2026, 2, 28)
    assert date_utils.parse_relative("last month", date(2024, 3, 31)) == date(2024, 2, 29)
    assert date_utils.parse_relative("next month", date(2026, 12, 15)) == date(2027, 1, 15)
    assert date_utils.parse_relative("last month", date(2026, 1, 15)) == date(2025, 12, 15)


def test_weekday_words_still_parse():
    base = date(2026, 9, 23)
    assert date_utils.parse_relative("next monday", base) == date(2026, 9, 28)
    assert date_utils.parse_relative("next mon", base) == date(2026, 9, 28)
    assert date_utils.parse_relative("next tues", base) == date(2026, 9, 29)
    assert date_utils.parse_relative("last wednesday", base) == date(2026, 9, 16)
    assert date_utils.parse_relative("next week", base) == date(2026, 9, 30)


def test_non_day_words_are_rejected():
    import pytest
    for expr in ("next monthly", "next mongoose", "next sunset"):
        with pytest.raises(ValueError):
            date_utils.parse_relative(expr, date(2026, 9, 23))


# --- validate_org_dates (pre-commit gate) -------------------------------------


def test_frontmatter_check_ignores_the_body():
    body_only = "# Notes\n\ndate: 2026-09-24\n\nlater\n\nday: Mon\n"
    assert validate_org_dates.check_text(body_only, "n.md") == ([], body_only)
    body_day = "---\ndate: 2026-09-24\n---\n\n```yaml\nday: Mon\n```\n"
    assert validate_org_dates.check_text(body_day, "n.md") == ([], body_day)


def test_frontmatter_check_still_fixes_frontmatter():
    text = "---\ndate: 2026-09-24\nday: Mon\n---\n\nbody\n"
    problems, fixed = validate_org_dates.check_text(text, "n.md")
    assert len(problems) == 1
    assert fixed == "---\ndate: 2026-09-24\nday: Thu\n---\n\nbody\n"
