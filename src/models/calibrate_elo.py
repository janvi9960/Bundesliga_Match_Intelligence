
import itertools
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


TRAIN_END = 2018
TEST_START = 2019

K_VALUES = [24, 30, 36, 42, 48, 54, 60]
HOME_ADVANTAGE_VALUES = [60, 70, 80, 90, 100, 110, 120]


def get_outcome(match):
    home_goals = match[6]
    away_goals = match[7]

    if home_goals > away_goals:
        return 0
    elif home_goals == away_goals:
        return 1
    return 2


def calculate_probabilities(home_rating, away_rating,
                            home_advantage, draw_rate):

    expected_home = expected_score(
        home_rating,
        away_rating,
        home_advantage
    )

    non_draw_probability = 1 - draw_rate

    return [
        non_draw_probability * expected_home,
        draw_rate,
        non_draw_probability * (1 - expected_home)
    ]


def brier_score(predictions):
    if not predictions:
        return None

    total = 0

    for probabilities, actual in predictions:
        total += sum(
            (probabilities[i] - actual[i]) ** 2
            for i in range(3)
        )

    return total / len(predictions)


def accuracy_score(predictions):
    if not predictions:
        return None

    correct = 0

    for probabilities, actual in predictions:
        predicted_class = max(
            range(3),
            key=lambda i: probabilities[i]
        )

        actual_class = actual.index(1)

        if predicted_class == actual_class:
            correct += 1

    return correct / len(predictions)


def outcome_vector(match):
    outcome = get_outcome(match)

    vector = [0, 0, 0]
    vector[outcome] = 1

    return vector


def baseline_probabilities(training_matches):
    counts = [0, 0, 0]

    for match in training_matches:
        counts[get_outcome(match)] += 1

    total = sum(counts)

    return [count / total for count in counts]


def make_predictions(matches, team_seasons, k_factor,
                     home_advantage, draw_rate):

    ratings = defaultdict(lambda: 1500.0)

    history = build_team_league_history(team_seasons)

    matches = sorted(
        matches,
        key=lambda row: (row[2], row[3], row[0])
    )

    predictions = []
    current_season = None

    for (season, kickoff), group in groupby(
        matches,
        key=lambda row: (row[2], row[3])
    ):

        if season != current_season:

            previous_bl1_teams = [
                team_id
                for (team_id, year), league in history.items()
                if year == season - 1 and league == "bl1"
            ]

            if previous_bl1_teams:
                bl1_average = sum(
                    ratings[team_id]
                    for team_id in previous_bl1_teams
                ) / len(previous_bl1_teams)
            else:
                bl1_average = 1500.0

            for (team_id, year), league in history.items():

                if (
                    year == season
                    and league == "bl1"
                    and history.get((team_id, season - 1)) == "bl2"
                ):
                    ratings[team_id] = bl1_average

            current_season = season

        simultaneous_matches = list(group)

        rating_changes = defaultdict(float)

        for match in simultaneous_matches:

            (
                match_id,
                league,
                year,
                kickoff_time,
                home,
                away,
                home_goals,
                away_goals
            ) = match

            # Predict before updating ratings.
            probabilities = calculate_probabilities(
                ratings[home],
                ratings[away],
                home_advantage,
                draw_rate
            )

            predictions.append((
                match,
                probabilities,
                outcome_vector(match)
            ))

            expected = expected_score(
                ratings[home],
                ratings[away],
                home_advantage
            )

            actual = actual_score(
                home_goals,
                away_goals
            )

            multiplier = goal_difference_multiplier(
                home_goals,
                away_goals
            )

            change = (
                k_factor
                * multiplier
                * (actual - expected)
            )

            rating_changes[home] += change
            rating_changes[away] -= change

        # Update only after all simultaneous matches
        # have been evaluated.
        for team_id, change in rating_changes.items():
            ratings[team_id] += change

    return predictions


def main():

    print("========== LOADING DATA ==========")

    matches = load_matches()
    team_seasons = load_team_seasons()

    training_matches = [
        match for match in matches
        if match[2] <= TRAIN_END
    ]

    test_matches = [
        match for match in matches
        if match[2] >= TEST_START
    ]

    print("Total matches:", len(matches))
    print("Training matches:", len(training_matches))
    print("Testing matches:", len(test_matches))

    # Draw probability is estimated from training data only.
    draw_rate = sum(
        get_outcome(match) == 1
        for match in training_matches
    ) / len(training_matches)

    baseline = baseline_probabilities(training_matches)

    print("\nTraining draw rate:", round(draw_rate, 4))

    print("\n========== PARAMETER CALIBRATION ==========")

    results = []

    for k_factor, home_advantage in itertools.product(
        K_VALUES,
        HOME_ADVANTAGE_VALUES
    ):

        predictions = make_predictions(
            training_matches,
            team_seasons,
            k_factor,
            home_advantage,
            draw_rate
        )

        training_predictions = [
            (probabilities, actual)
            for match, probabilities, actual in predictions
        ]

        score = brier_score(training_predictions)

        results.append({
            "k_factor": k_factor,
            "home_advantage": home_advantage,
            "brier": score
        })

        print(
            f"K={k_factor:2d}, "
            f"Home Advantage={home_advantage:2d}, "
            f"Training Brier={score:.4f}"
        )

    best = min(results, key=lambda item: item["brier"])

    print("\n========== BEST PARAMETERS ==========")
    print("K-factor:", best["k_factor"])
    print("Home advantage:", best["home_advantage"])
    print("Training Brier:", round(best["brier"], 4))

    print("\n========== UNSEEN TEST EVALUATION ==========")

    all_predictions = make_predictions(
        matches,
        team_seasons,
        best["k_factor"],
        best["home_advantage"],
        draw_rate
    )

    test_predictions = [
        (probabilities, actual)
        for match, probabilities, actual in all_predictions
        if match[2] >= TEST_START
    ]

    elo_brier = brier_score(test_predictions)
    elo_accuracy = accuracy_score(test_predictions)

    baseline_predictions = [
        (baseline, actual)
        for match, probabilities, actual in all_predictions
        if match[2] >= TEST_START
    ]

    baseline_brier = brier_score(baseline_predictions)
    baseline_accuracy = accuracy_score(baseline_predictions)

    print("Test matches:", len(test_predictions))

    print("\nELO MODEL")
    print("Brier score:", round(elo_brier, 4))
    print("Accuracy:", round(elo_accuracy, 4))

    print("\nBASELINE MODEL")
    print("Brier score:", round(baseline_brier, 4))
    print("Accuracy:", round(baseline_accuracy, 4))

    print("\n========== MODEL COMPARISON ==========")

    if elo_brier < baseline_brier:
        print("Elo has a better Brier score than the baseline.")
    else:
        print("Elo does not outperform the baseline on Brier score.")

    if elo_accuracy > baseline_accuracy:
        print("Elo has higher prediction accuracy.")
    else:
        print("Elo does not have higher prediction accuracy.")


if __name__ == "__main__":
    main()

