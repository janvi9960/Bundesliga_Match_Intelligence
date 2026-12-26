
import pytest

from src.etl.transform_data import (
    get_final_result,
    transform_match
)


def test_get_final_result_selects_after_90_minutes():
    match = {
        "matchResults": [
            {
                "resultTypeKind": "HalfTime",
                "pointsTeam1": 1,
                "pointsTeam2": 0
            },
            {
                "resultTypeKind": "After90Minutes",
                "pointsTeam1": 2,
                "pointsTeam2": 1
            }
        ]
    }

    result = get_final_result(match)

    assert result["pointsTeam1"] == 2
    assert result["pointsTeam2"] == 1


def test_get_final_result_returns_none_when_missing():
    match = {"matchResults": []}

    assert get_final_result(match) is None


def test_transform_match_identifies_home_win():
    match = {
        "matchID": 1001,
        "leagueShortcut": "bl1",
        "leagueSeason": 2020,
        "matchDateTimeUTC": "2020-08-15T14:30:00Z",
        "team1": {"teamId": 1, "teamName": "Team A"},
        "team2": {"teamId": 2, "teamName": "Team B"},
        "location": {
            "locationID": 10,
            "locationCity": "Berlin",
            "locationStadium": "Example Stadium"
        },
        "matchIsFinished": True,
        "matchResults": [
            {
                "resultTypeKind": "After90Minutes",
                "pointsTeam1": 2,
                "pointsTeam2": 1
            }
        ]
    }

    result = transform_match(match)

    assert result["outcome"] == "Home Win"
    assert result["home_goals"] == 2
    assert result["away_goals"] == 1
    assert result["result_found"] is True


def test_transform_match_identifies_draw():
    match = {
        "matchResults": [
            {
                "resultTypeKind": "After90Minutes",
                "pointsTeam1": 1,
                "pointsTeam2": 1
            }
        ]
    }

    result = transform_match(match)

    assert result["outcome"] == "Draw"


def test_transform_match_handles_missing_result():
    match = {
        "matchID": 1002,
        "team1": {"teamId": 1},
        "team2": {"teamId": 2},
        "matchResults": []
    }

    result = transform_match(match)

    assert result["home_goals"] is None
    assert result["away_goals"] is None
    assert result["outcome"] is None
    assert result["result_found"] is False
