
import csv
from pathlib import Path

from src.models.calibrate_probabilities import (
    load_matches,
    load_team_seasons,
    generate_rating_features,
    predict_probabilities
)

BEST_A = -0.8
BEST_B = -0.8
TEST_START = 2019
NUMBER_OF_BINS = 10


def evaluate_calibration(records):
    outcomes = ["Home Win", "Draw", "Away Win"]
    all_bins = []

    for class_index, outcome_name in enumerate(outcomes):
        print(f"\n========== {outcome_name.upper()} CALIBRATION ==========")

        for bin_index in range(NUMBER_OF_BINS):
            lower = bin_index / NUMBER_OF_BINS
            upper = (bin_index + 1) / NUMBER_OF_BINS

            selected = [
                record for record in records
                if lower <= record["probabilities"][class_index] < upper
                or (
                    bin_index == NUMBER_OF_BINS - 1
                    and record["probabilities"][class_index] == 1
                )
            ]

            if not selected:
                continue

            average_predicted = sum(
                r["probabilities"][class_index] for r in selected
            ) / len(selected)

            observed = sum(
                r["actual"][class_index] for r in selected
            ) / len(selected)

            row = {
                "outcome": outcome_name,
                "bin": f"{lower:.1f}-{upper:.1f}",
                "matches": len(selected),
                "predicted": round(average_predicted, 4),
                "observed": round(observed, 4)
            }

            all_bins.append(row)

            print(
                f"{lower:.1f}-{upper:.1f} | "
                f"Matches: {len(selected):4d} | "
                f"Predicted: {average_predicted:.3f} | "
                f"Observed: {observed:.3f}"
            )

    return all_bins


def main():
    print("========== LOADING DATA ==========")

    matches = load_matches()
    team_seasons = load_team_seasons()

    records = generate_rating_features(matches, team_seasons)

    testing = [
        record for record in records
        if record["match"][2] >= TEST_START
    ]

    print("Test matches:", len(testing))

    print("\n========== GENERATING PREDICTIONS ==========")

    for record in testing:
        record["probabilities"] = predict_probabilities(
            record["rating_difference"],
            BEST_A,
            BEST_B
        )

    print("\n========== CALIBRATION EVALUATION ==========")

    calibration_rows = evaluate_calibration(testing)

    output_path = Path("outputs/reports")
    output_path.mkdir(parents=True, exist_ok=True)

    csv_path = output_path / "probability_calibration_bins.csv"

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "outcome",
                "bin",
                "matches",
                "predicted",
                "observed"
            ]
        )

        writer.writeheader()
        writer.writerows(calibration_rows)

    print("\nSaved:", csv_path)


if __name__ == "__main__":
    main()

