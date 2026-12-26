
import csv
from pathlib import Path

from src.models.elo_model import load_matches, load_team_seasons
from src.models.calibrate_elo import (
    TRAIN_END,
    TEST_START,
    get_outcome,
    make_predictions,
    baseline_probabilities,
    brier_score,
    accuracy_score
)


K_FACTOR = 36
HOME_ADVANTAGE = 80
N_BINS = 10


def calculate_calibration(predictions, outcome_index):

    bins = []

    for bin_number in range(N_BINS):

        lower = bin_number / N_BINS
        upper = (bin_number + 1) / N_BINS

        selected = []

        for probabilities, actual in predictions:

            probability = probabilities[outcome_index]

            if bin_number == N_BINS - 1:
                if lower <= probability <= upper:
                    selected.append((probability, actual))
            elif lower <= probability < upper:
                selected.append((probability, actual))

        if selected:

            average_predicted = sum(
                item[0] for item in selected
            ) / len(selected)

            observed_frequency = sum(
                item[1][outcome_index]
                for item in selected
            ) / len(selected)

            bins.append({
                "bin": f"{lower:.1f}-{upper:.1f}",
                "count": len(selected),
                "predicted": average_predicted,
                "observed": observed_frequency
            })

    return bins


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

    draw_rate = sum(
        get_outcome(match) == 1
        for match in training_matches
    ) / len(training_matches)

    print("Training matches:", len(training_matches))
    print("Testing matches:", len(test_matches))
    print("K-factor:", K_FACTOR)
    print("Home advantage:", HOME_ADVANTAGE)

    print("\n========== GENERATING TEST PREDICTIONS ==========")

    all_predictions = make_predictions(
        matches,
        team_seasons,
        K_FACTOR,
        HOME_ADVANTAGE,
        draw_rate
    )

    test_predictions = [
        (probabilities, actual)
        for match, probabilities, actual in all_predictions
        if match[2] >= TEST_START
    ]

    print("Test predictions:", len(test_predictions))

    print("\n========== OVERALL PERFORMANCE ==========")

    elo_brier = brier_score(test_predictions)
    elo_accuracy = accuracy_score(test_predictions)

    baseline = baseline_probabilities(training_matches)

    baseline_predictions = [
        (baseline, actual)
        for match, probabilities, actual in all_predictions
        if match[2] >= TEST_START
    ]

    baseline_brier = brier_score(baseline_predictions)
    baseline_accuracy = accuracy_score(baseline_predictions)

    print(f"Elo Brier score: {elo_brier:.4f}")
    print(f"Baseline Brier score: {baseline_brier:.4f}")
    print(f"Elo accuracy: {elo_accuracy:.4f}")
    print(f"Baseline accuracy: {baseline_accuracy:.4f}")

    outcome_names = [
        "Home Win",
        "Draw",
        "Away Win"
    ]

    output_rows = []

    print("\n========== PROBABILITY CALIBRATION ==========")

    for index, outcome_name in enumerate(outcome_names):

        print(f"\n--- {outcome_name} ---")

        bins = calculate_calibration(
            test_predictions,
            index
        )

        print(
            f"{'Probability':<15}"
            f"{'Matches':<12}"
            f"{'Predicted':<15}"
            f"{'Observed':<15}"
        )

        for item in bins:

            print(
                f"{item['bin']:<15}"
                f"{item['count']:<12}"
                f"{item['predicted']:<15.4f}"
                f"{item['observed']:<15.4f}"
            )

            output_rows.append({
                "outcome": outcome_name,
                **item
            })

    output_folder = Path("outputs/reports")
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = (
        output_folder / "elo_calibration_results.csv"
    )

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "outcome",
                "bin",
                "count",
                "predicted",
                "observed"
            ]
        )

        writer.writeheader()
        writer.writerows(output_rows)

    print("\n========== EXPORT COMPLETED ==========")
    print("Saved:", output_file)


if __name__ == "__main__":
    main()


