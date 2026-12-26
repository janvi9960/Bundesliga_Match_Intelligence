
import json
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = BASE_DIR / "data" / "raw"


def load_table_data(league, season):
    """Load official league standings for one season."""

    filename = f"{league}_table_{season}.json"
    file_path = RAW_DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(f"Expected a list in {filename}")

    return data


def get_available_table_seasons(league):
    """Discover available league-table seasons from raw JSON files."""

    pattern = re.compile(
        rf"^{re.escape(league)}_table_(\d{{4}})\.json$"
    )

    seasons = []

    for file_path in RAW_DATA_DIR.glob(f"{league}_table_*.json"):
        match = pattern.match(file_path.name)

        if match:
            seasons.append(int(match.group(1)))

    return sorted(seasons)


def transform_table(league, season, table):
    """Transform official standings into clean records."""

    transformed_rows = []

    for position, team in enumerate(table, start=1):

        transformed_rows.append({
            "league": league,
            "season": season,
            "position": position,
            "team_id": team.get("teamId"),
            "team_name": team.get("teamName"),
            "short_name": team.get("shortName"),
            "matches_played": team.get("matches"),
            "wins": team.get("won"),
            "draws": team.get("draw"),
            "losses": team.get("lost"),
            "goals_for": team.get("goals"),
            "goals_against": team.get("opponentGoals"),
            "goal_difference": team.get("goalDiff"),
            "points": team.get("points")
        })

    return transformed_rows


if __name__ == "__main__":

    import pandas as pd

    all_tables = []

    for league in ["bl1", "bl2"]:

        seasons = get_available_table_seasons(league)

        if not seasons:
            raise FileNotFoundError(
                f"No league-table files found for {league.upper()}"
            )

        for season in seasons:

            table = load_table_data(league, season)

            clean_table = transform_table(
                league,
                season,
                table
            )

            all_tables.extend(clean_table)

            print(
                f"Transformed {league.upper()} {season}: "
                f"{len(clean_table)} teams"
            )

    df = pd.DataFrame(all_tables)

    OUTPUT_DIR = BASE_DIR / "outputs" / "processed"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_DIR / "league_tables.csv"

    df.to_csv(
        output_file,
        index=False,
        encoding="utf-8"
    )

    print("\n========== TABLE TRANSFORMATION SUMMARY ==========")
    print("Total team-season records:", len(df))
    print("CSV saved successfully!")
    print("Output file:", output_file)
