
import json
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = BASE_DIR / "data" / "raw"


def load_match_data(league: str, season: int):
    """Load match data for a selected league and season."""

    filename = f"{league}_{season}.json"
    file_path = RAW_DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(f"Expected a list in {filename}")

    return data


def get_available_seasons(league: str):
    """Discover available seasons from local raw match files."""

    pattern = re.compile(rf"^{re.escape(league)}_(\d{{4}})\.json$")
    seasons = []

    for file_path in RAW_DATA_DIR.glob(f"{league}_*.json"):
        match = pattern.match(file_path.name)

        if match:
            seasons.append(int(match.group(1)))

    return sorted(seasons)


def load_all_match_data():
    """Load all locally available Bundesliga 1 and 2 match files."""

    all_matches = []

    for league in ["bl1", "bl2"]:

        seasons = get_available_seasons(league)

        if not seasons:
            raise FileNotFoundError(
                f"No raw match files found for {league.upper()}"
            )

        for season in seasons:

            matches = load_match_data(league, season)

            all_matches.extend(matches)

            print(
                f"Loaded {league.upper()} {season}: "
                f"{len(matches)} matches"
            )

    return all_matches


if __name__ == "__main__":

    all_matches = load_all_match_data()

    print("\n========== EXTRACTION SUMMARY ==========")
    print("Total matches extracted:", len(all_matches))
    print("Extraction completed successfully!")
