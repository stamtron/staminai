"""Coach race-pace set notation: "4x400@10k(1')" -> goal paces and rep times."""

import pytest

from src.analytics.race_pace_sets import goal_pace_for, parse_race_pace_sets, summarize_race_pace_sets
from src.status_labels import annotate_race_paces

PACES = {5: 250, 10: 270, 21: 284, 42: 330}

COACH_SESSION = """3km προθέρμανση
δυναμικές διατάσεις
δρομικές ασκήσεις
1600@42k(90'')
4x400@10k(1')
2x800@21k(90'')
4x400@10k(1')
διατάσεις"""


def test_parses_coach_session():
    sets = parse_race_pace_sets(COACH_SESSION, PACES)
    assert [(s["reps"], s["distance_m"], s["race_km"], s["rest_sec"]) for s in sets] == [
        (1, 1600, 42, 90),
        (4, 400, 10, 60),
        (2, 800, 21, 90),
        (4, 400, 10, 60),
    ]
    assert [s["pace_sec_km"] for s in sets] == [330, 270, 284, 270]
    assert sets[0]["rep_sec"] == pytest.approx(528)    # 8:48
    assert sets[1]["rep_sec"] == pytest.approx(108)    # 1:48
    assert sets[2]["rep_sec"] == pytest.approx(227.2)  # 3:47
    totals = summarize_race_pace_sets(sets)
    assert totals == {"sets": 4, "work_m": 6400, "work_sec": pytest.approx(1846.4)}


@pytest.mark.parametrize(
    ("text", "reps", "dist_m", "race", "rest"),
    [
        ("3x1km@21.1k(2')", 3, 1000, 21, 120),
        ("2χ3@42k", 2, 3000, 42, None),
        ("6 X 200m @ 5k (45\")", 6, 200, 5, 45),
        ("5×1000μ@10κ(90″)", 5, 1000, 10, 90),
        ("1,5km@21k(1,5')", 1, 1500, 21, 90),
        ("8x300@5k(60)", 8, 300, 5, 60),
    ],
)
def test_notation_variants(text, reps, dist_m, race, rest):
    (s,) = parse_race_pace_sets(text, PACES)
    assert (s["reps"], s["distance_m"], s["race_km"], s["rest_sec"]) == (reps, dist_m, race, rest)


def test_unconfigured_race_has_no_pace():
    (s,) = parse_race_pace_sets("4x1km@15k(1')", PACES)
    assert s["pace_sec_km"] is None and s["rep_sec"] is None
    assert summarize_race_pace_sets([s])["work_sec"] is None


def test_ignores_non_race_text():
    assert parse_race_pace_sets("10km @ 5:15 χαλαρά\n3km προθέρμανση", PACES) == []
    assert parse_race_pace_sets("", PACES) == []
    assert parse_race_pace_sets("8km@42km", PACES) == []


def test_goal_pace_for_maps_decimal_races():
    assert goal_pace_for("21.1", PACES) == 284
    assert goal_pace_for("42,195", PACES) == 330
    assert goal_pace_for("15", PACES) is None


def test_annotate_race_paces():
    out = annotate_race_paces("1600@42k(90'')\n4x400@10k(1')\n3x1km@15k", PACES)
    assert out == "1600@42k (5:30/χλμ)(90'')\n4x400@10k (4:30/χλμ)(1')\n3x1km@15k"
    assert annotate_race_paces(out, PACES) == out
    assert annotate_race_paces("", PACES) == ""
