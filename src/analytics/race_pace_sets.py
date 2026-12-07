"""
Decode coach race-pace sets such as ``1600@42k(90'')`` or ``4x400@10k(1')``.

``@<N>k`` means "at goal <N>K race pace" and resolves through
``config.RACE_GOAL_PACES_SEC_KM``. The parenthesised value is the recovery:
``''`` / ``"`` = seconds, ``'`` = minutes. Output is numbers only; callers
render it (``status_labels.annotate_race_paces``, the dashboard decoder).
"""

import re

from src.config import RACE_GOAL_PACES_SEC_KM, RACE_SET_UNITLESS_METRES_MIN

# "@42k", "@ 21.1k", "@10κ" (Greek kappa). The trailing lookahead stops "@42km".
RACE_TOKEN_RE = re.compile(r"@\s*(?P<race>\d{1,2}(?:[.,]\d{1,4})?)\s*[kκ](?![a-zα-ω])", re.IGNORECASE)

_SET_RE = re.compile(
    r"(?:(?P<reps>\d{1,2})\s*[xχ×]\s*)?"
    r"(?P<dist>\d{1,5}(?:[.,]\d{1,3})?)\s*(?P<unit>km|χλμ|m|μ)?\s*"
    r"@\s*(?P<race>\d{1,2}(?:[.,]\d{1,4})?)\s*[kκ](?![a-zα-ω])"
    r"(?:\s*\(\s*(?P<rest>\d{1,3}(?:[.,]\d{1,2})?)\s*(?P<rest_unit>''|\"|″|΄΄|'|′|΄|sec|s|min)?\s*\))?",
    re.IGNORECASE,
)

_MINUTE_MARKS = {"'", "′", "΄", "min"}


def _num(text: str) -> float:
    return float(text.replace(",", "."))


def race_key(race_text: str) -> int:
    """'21.1' -> 21, '42,195' -> 42, '10' -> 10."""
    return int(_num(race_text))


def goal_pace_for(race_text: str, paces: dict[int, int] | None = None) -> int | None:
    """Goal pace (sec/km) for an @<N>k token value, or None if not configured."""
    pace = (paces if paces is not None else RACE_GOAL_PACES_SEC_KM).get(race_key(race_text))
    return pace if pace and pace > 0 else None


def parse_race_pace_sets(text: str, paces: dict[int, int] | None = None) -> list[dict]:
    """
    Every race-pace set in ``text``, in order.

    Each set: ``reps``, ``distance_m``, ``race_km``, ``pace_sec_km`` (None when
    no goal pace is configured for that race), ``rest_sec`` (None if absent),
    ``rep_sec`` / ``work_sec`` (None without a pace), ``work_m`` and ``match``
    (the source text, for highlighting).
    """
    sets = []
    for m in _SET_RE.finditer(text or ""):
        reps = int(m["reps"]) if m["reps"] else 1
        dist = _num(m["dist"])
        unit = (m["unit"] or "").lower()
        is_km = unit in ("km", "χλμ") or (not unit and dist < RACE_SET_UNITLESS_METRES_MIN)
        dist_m = dist * 1000.0 if is_km else dist
        if reps <= 0 or dist_m <= 0:
            continue

        rest_sec = None
        if m["rest"]:
            rest = _num(m["rest"])
            mark = (m["rest_unit"] or "").lower()
            # Unmarked "(90)" is read as seconds, like the '' mark.
            rest_sec = rest * 60.0 if mark in _MINUTE_MARKS else rest

        pace = goal_pace_for(m["race"], paces)
        rep_sec = pace * dist_m / 1000.0 if pace else None
        sets.append({
            "reps": reps,
            "distance_m": dist_m,
            "race_km": race_key(m["race"]),
            "pace_sec_km": pace,
            "rest_sec": rest_sec,
            "rep_sec": rep_sec,
            "work_m": reps * dist_m,
            "work_sec": rep_sec * reps if rep_sec is not None else None,
            "match": m.group(0).strip(),
        })
    return sets


def summarize_race_pace_sets(sets: list[dict]) -> dict:
    """Totals across sets: work distance, and work time when every set has a pace."""
    work_m = sum(s["work_m"] for s in sets)
    times = [s["work_sec"] for s in sets]
    work_sec = sum(times) if times and all(t is not None for t in times) else None
    return {"sets": len(sets), "work_m": work_m, "work_sec": work_sec}
