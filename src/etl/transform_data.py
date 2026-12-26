
from datetime import datetime
from pathlib import Path


def get_final_result(match):
    """
    Extract the official final match result.

    Prefer After90Minutes.
    Use the verified historical fallback for BL2 2010.
    """

    results = match.get("matchResults") or []

    # Standard result selection
    for result in results:
        if result.get("resultTypeKind") == "After90Minutes":
            return result

    # Historical API fallback
    for result in results:
        if (
            result.get("resultName") == "Endergebnis"
            and "offiziellen Spielzeit"
            in (result.get("resultDescription") or "")
        ):
            return result

    return None


def transform_match(match):
    """
    Convert one raw match record into a clean dictionary.
    """

    final_result = get_final_result(match)

    team1 = match.get("team1") or {}
    team2 = match.get("team2") or {}
    location = match.get("location") or {}

    match_date = match.get("matchDateTimeUTC") or match.get("matchDateTime")

    if match_date:
        try:
            match_date = datetime.fromisoformat(
                match_date.replace("Z", "+00:00")
            ).isoformat()
        except ValueError:
            pass

    # Extract official final scores
    home_goals = (
        final_result.get("pointsTeam1")
        if final_result else None
    )

    away_goals = (
        final_result.get("pointsTeam2")
        if final_result else None
    )

    # Calculate match outcome
    if home_goals is None or away_goals is None:
        outcome = None
    elif home_goals > away_goals:
        outcome = "Home Win"
    elif home_goals < away_goals:
        outcome = "Away Win"
    else:
        outcome = "Draw"

    return {
        "match_id": match.get("matchID"),
        "league": match.get("leagueShortcut"),
        "season": match.get("leagueSeason"),
        "match_date": match_date,

        "home_team_id": team1.get("teamId"),
        "home_team": team1.get("teamName"),

        "away_team_id": team2.get("teamId"),
        "away_team": team2.get("teamName"),

        "home_goals": home_goals,
        "away_goals": away_goals,

        "outcome": outcome,

        "venue_id": location.get("locationID"),
        "city": location.get("locationCity"),
        "stadium": location.get("locationStadium"),

        "is_finished": match.get("matchIsFinished"),
        "result_found": final_result is not None
    }


if __name__ == "__main__":

    import pandas as pd
    from extract_data import load_all_match_data

    # Load raw match data
    raw_matches = load_all_match_data()

    # Transform raw matches
    clean_matches = [
        transform_match(match)
        for match in raw_matches
    ]

    # Convert to DataFrame
    df = pd.DataFrame(clean_matches)
    assert df["match_id"].is_unique, "Duplicate match IDs found!"

    # Output directory
    BASE_DIR = Path(__file__).resolve().parents[2]
    OUTPUT_DIR = BASE_DIR / "outputs" / "processed"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save CSV
    output_file = OUTPUT_DIR / "matches.csv"
    df.to_csv(output_file, index=False, encoding="utf-8")

    print("\n========== TRANSFORMATION SUMMARY ==========")
    print("Total matches saved:", len(df))
    print("Expected matches:", len(raw_matches))

    print("\nMatch outcome distribution:")
    print(df["outcome"].value_counts(dropna=False).to_string())

    print("\nMissing outcomes:", df["outcome"].isna().sum())

    print("\nCSV saved successfully!")
    print("Output file:", output_file)
