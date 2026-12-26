
import pytest

from src.models.elo_model import (
    expected_score,
    actual_score,
    goal_difference_multiplier,
    update_ratings,
    build_team_league_history,
    identify_league_changes
)


def test_expected_score_equal_ratings():
    result = expected_score(1500, 1500, 0)

    assert result == pytest.approx(0.5)


def test_home_advantage_increases_expected_score():
    without_advantage = expected_score(1500, 1500, 0)
    with_advantage = expected_score(1500, 1500, 80)

    assert with_advantage > without_advantage


def test_actual_score_home_win():
    assert actual_score(3, 1) == 1.0


def test_actual_score_draw():
    assert actual_score(2, 2) == 0.5


def test_goal_difference_multiplier():
    assert goal_difference_multiplier(2, 2) == 1.0

    assert goal_difference_multiplier(3, 1) > 1.0


def test_update_ratings_preserves_total_rating():
    home, away = update_ratings(
        home_rating=1500,
        away_rating=1500,
        actual=1.0,
        expected=0.5,
        k_factor=36,
        multiplier=1.0
    )

    assert home == pytest.approx(1518)
    assert away == pytest.approx(1482)
    assert home + away == pytest.approx(3000)


def test_identify_league_changes():
    team_seasons = [
        ("bl1", 2020, 10),
        ("bl2", 2021, 10),
        ("bl2", 2020, 20),
        ("bl1", 2021, 20)
    ]

    history = build_team_league_history(team_seasons)

    changes = identify_league_changes(history)

    assert len(changes) == 2

    assert changes[0]["team_id"] == 10
    assert changes[0]["previous_league"] == "bl1"
    assert changes[0]["current_league"] == "bl2"

    assert changes[1]["team_id"] == 20
    assert changes[1]["previous_league"] == "bl2"
    assert changes[1]["current_league"] == "bl1"
