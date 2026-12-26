
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_FOLDER = PROJECT_ROOT / "data" / "raw"


def main():
    for file in sorted(RAW_DATA_FOLDER.glob("bl2_table_*.json")):
        data = json.loads(file.read_text(encoding="utf-8"))

        total_matches = sum(
            team.get("matches", 0) or 0
            for team in data
        )

        total_points = sum(
            team.get("points", 0) or 0
            for team in data
        )

        if total_matches == 0 and total_points == 0:
            print(file.name, "- PLACEHOLDER DATA")


if __name__ == "__main__":
    main()
