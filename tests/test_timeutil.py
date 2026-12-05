"""Week-progress classification shared by the coach brief and weekly feedback."""

from datetime import date

from src.timeutil import week_progress

MON, SUN = "2026-11-30", "2026-12-06"


def test_mid_week_counts_today_as_completed():
    p = week_progress(MON, SUN, today=date(2026, 12, 3))  # Thursday
    assert p.phase == "in_progress"
    assert p.is_in_progress
    assert (p.days_completed, p.days_remaining) == (4, 3)
    assert p.weekday_name == "Thursday"


def test_week_bounds_are_inclusive():
    assert week_progress(MON, SUN, today=date(2026, 11, 30)).days_completed == 1
    sunday = week_progress(MON, SUN, today=date(2026, 12, 6))
    assert sunday.is_in_progress
    assert (sunday.days_completed, sunday.days_remaining) == (7, 0)


def test_past_and_future_weeks():
    past = week_progress(MON, SUN, today=date(2026, 12, 7))
    assert (past.phase, past.days_completed, past.days_remaining) == ("completed", 7, 0)
    future = week_progress(MON, SUN, today=date(2026, 11, 29))
    assert (future.phase, future.days_completed, future.days_remaining) == ("future", 0, 7)


def test_accepts_datetime_strings():
    p = week_progress("2026-11-30T00:00:00Z", "2026-12-06T23:59:59Z", today=date(2026, 12, 1))
    assert p.days_completed == 2


def test_missing_or_bad_bounds_return_none():
    assert week_progress(None, SUN) is None
    assert week_progress(MON, "") is None
    assert week_progress("not-a-date", SUN) is None
