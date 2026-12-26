
import math
import csv
from pathlib import Path
from collections import defaultdict
from itertools import groupby

from src.models.elo_model import (
    load_matches,
    load_team_seasons,
    build_team_league_history,
    expected_score,
    actual_score,
    goal_difference_multiplier
)


K_FACTOR = 36
HOME_ADVANTAGE = 80
TRAIN_END = 2018
TEST_START = 2019


def sigmoid(value):
    return 1 / (1 + math.exp(-max(-30, min(30, value))))


def outcome_vector(match):
    home, away = match[6], match[7]

    if home > away:
        return [1, 0, 0]
    elif home == away:
        return [0, 1, 0]

    return [0, 0, 1]


def generate_rating_features(matches, team_seasons):

    ratings = defaultdict(lambda: 1500.0)
    history = build_team_league_history(team_seasons)

    matches = sorted(
        matches,
        key=lambda row: (row[2], row[3], row[0])
    )

    features = []
    current_season = None

    for (season, kickoff), group in groupby(
        matches,
        key=lambda row: (row[2], row[3])
    ):

        if season != current_season:

            previous_bl1 = [
                team_id
                for (team_id, year), league in history.items()
                if year == season - 1 and league == "bl1"
            ]

            average = (
                sum(ratings[t] for t in previous_bl1)
                / len(previous_bl1)
                if previous_bl1 else 1500.0
            )

            for (team_id, year), league in history.items():

                if (
                    year == season
                    and league == "bl1"
                    and history.get((team_id, season - 1)) == "bl2"
                ):
                    ratings[team_id] = average

            current_season = season

        group = list(group)
        changes = defaultdict(float)

        for match in group:

            (
                match_id, league, year, kickoff_time,
                home, away, home_goals, away_goals
            ) = match

            # Capture ratings before updating.
            home_rating = ratings[home]
            away_rating = ratings[away]

            rating_difference = home_rating - away_rating

            features.append({
                "match": match,
                "rating_difference": rating_difference,
                "actual": outcome_vector(match)
            })

            expected = expected_score(
                home_rating,
                away_rating,
                HOME_ADVANTAGE
            )

            actual = actual_score(home_goals, away_goals)

            multiplier = goal_difference_multiplier(
                home_goals,
                away_goals
            )

            change = K_FACTOR * multiplier * (actual - expected)

            changes[home] += change
            changes[away] -= change

        # Apply changes after all simultaneous matches.
        for team_id, change in changes.items():
            ratings[team_id] += change

    return features


def predict_probabilities(rating_difference, a, b):

    # Draw probability decreases as the rating gap grows.
    draw_probability = sigmoid(
        a + b * abs(rating_difference) / 400
    )

    home_probability = (
        1 - draw_probability
    ) * sigmoid(
        rating_difference / 400 * math.log(10)
        + HOME_ADVANTAGE / 400 * math.log(10)
    )

    away_probability = (
        1 - draw_probability
    ) - home_probability

    return [
        home_probability,
        draw_probability,
        away_probability
    ]


def calculate_brier(records, a, b):

    total = 0

    for record in records:

        probabilities = predict_probabilities(
            record["rating_difference"],
            a,
            b
        )

        actual = record["actual"]

        total += sum(
            (probabilities[i] - actual[i]) ** 2
            for i in range(3)
        )

    return total / len(records)


def main():

    print("========== LOADING DATA ==========")

    matches = load_matches()
    team_seasons = load_team_seasons()

    print("Total matches:", len(matches))

    print("\n========== GENERATING CHRONOLOGICAL FEATURES ==========")

    records = generate_rating_features(
        matches,
        team_seasons
    )

    training = [
        r for r in records
        if r["match"][2] <= TRAIN_END
    ]

    testing = [
        r for r in records
        if r["match"][2] >= TEST_START
    ]

    print("Training matches:", len(training))
    print("Testing matches:", len(testing))

    print("\n========== DRAW PROBABILITY CALIBRATION ==========")

    # Search using training data only.
    a_values = [
        -1.8, -1.6, -1.4, -1.2,
        -1.0, -0.8, -0.6
    ]

    b_values = [
        -1.0, -0.8, -0.6, -0.4,
        -0.2, 0.0
    ]

    results = []

    for a in a_values:
        for b in b_values:

            score = calculate_brier(
                training,
                a,
                b
            )

            results.append({
                "a": a,
                "b": b,
                "brier": score
            })

    best = min(
        results,
        key=lambda item: item["brier"]
    )

    print("Best intercept:", best["a"])
    print("Best rating-gap coefficient:", best["b"])
    print("Training Brier:", round(best["brier"], 4))

    print("\n========== UNSEEN TEST EVALUATION ==========")

    test_brier = calculate_brier(
        testing,
        best["a"],
        best["b"]
    )

    print("Test matches:", len(testing))
    print("Test Brier:", round(test_brier, 4))

    print("\n========== DRAW PROBABILITY EXAMPLES ==========")

    for difference in [0, 50, 100, 200, 300]:

        probabilities = predict_probabilities(
            difference,
            best["a"],
            best["b"]
        )

        print(
            f"Rating difference {difference:3d}: "
            f"Home={probabilities[0]:.3f}, "
            f"Draw={probabilities[1]:.3f}, "
            f"Away={probabilities[2]:.3f}"
        )

    output_folder = Path("outputs/reports")
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / "draw_probability_calibration.csv"

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=["a", "b", "training_brier", "test_brier"]
        )

        writer.writeheader()

        writer.writerow({
            "a": best["a"],
            "b": best["b"],
            "training_brier": best["brier"],
            "test_brier": test_brier
        })

    print("\nSaved:", output_file)


if __name__ == "__main__":
    main()

