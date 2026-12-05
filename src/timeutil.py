"""Athlete-local clock helpers.

Activity dates come from Strava's ``start_date_local`` (athlete wall clock),
so "today" must be evaluated in ``ATHLETE_TIMEZONE`` rather than the host's
local time — otherwise a UTC server shifts days around midnight Athens time.
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from src.config import ATHLETE_TIMEZONE

logger = logging.getLogger(__name__)

WEEKDAY_NAMES_EN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def athlete_tz() -> ZoneInfo:
    return ZoneInfo(ATHLETE_TIMEZONE)


def now_local() -> datetime:
    """Timezone-aware current datetime in the athlete's timezone."""
    return datetime.now(athlete_tz())


def today_local() -> date:
    """Current calendar date in the athlete's timezone."""
    return now_local().date()


@dataclass(frozen=True)
class WeekProgress:
    """Where ``today`` sits relative to a Monday-Sunday training week.

    ``phase`` is ``in_progress``, ``completed`` or ``future``. ``days_completed``
    counts today as done (Monday = 1), so a completed week reports 7/0.
    """

    phase: str
    days_completed: int
    days_remaining: int
    weekday_name: str

    @property
    def is_in_progress(self) -> bool:
        return self.phase == "in_progress"


def week_progress(week_monday, week_sunday, today: date | None = None) -> WeekProgress | None:
    """Classify a week against today; None when the bounds are missing or unparseable."""
    if not week_monday or not week_sunday:
        return None
    try:
        mon = date.fromisoformat(str(week_monday)[:10])
        sun = date.fromisoformat(str(week_sunday)[:10])
    except ValueError:
        logger.debug("Unparseable week bounds: %r..%r", week_monday, week_sunday)
        return None
    today = today or today_local()
    name = WEEKDAY_NAMES_EN[today.weekday()]
    if mon <= today <= sun:
        done = today.weekday() + 1
        return WeekProgress("in_progress", done, 7 - done, name)
    if today > sun:
        return WeekProgress("completed", 7, 0, name)
    return WeekProgress("future", 0, 7, name)
