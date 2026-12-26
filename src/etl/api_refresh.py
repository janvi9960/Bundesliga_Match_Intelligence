
import json
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = BASE_DIR / "data" / "raw"

API_BASE_URL = "https://api.openligadb.de"


def fetch_json(url):
    """Fetch and decode JSON from OpenLigaDB."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Bundesliga-Match-Intelligence/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def get_last_changed_date(league, season, matchday):
    url = (
        f"{API_BASE_URL}/getlastchangedate/"
        f"{league}/{season}/{matchday}"
    )
    return fetch_json(url)


def get_matchday_matches(league, season, matchday):
    url = (
        f"{API_BASE_URL}/getmatchdata/"
        f"{league}/{season}/{matchday}"
    )
    return fetch_json(url)


def refresh_matchday_file(league, season, local_matches):
    """Refresh unfinished or changed matchdays."""

    matchdays = {}

    for match in local_matches:
        group = match.get("group") or {}
        matchday = group.get("groupOrderID")

        if matchday is not None:
            matchdays.setdefault(matchday, []).append(match)

    updated_matches = {
        match["matchID"]: match
        for match in local_matches
        if match.get("matchID") is not None
    }

    if len(updated_matches) != len(local_matches):
        raise ValueError(
            f"Missing or duplicate match IDs in "
            f"{league} {season} raw data."
        )

    changed_match_ids = set()
    changed_matchdays = 0
    changed_records = 0

    for matchday, matches in sorted(matchdays.items()):

        unfinished = any(
            not match.get("matchIsFinished", False)
            for match in matches
        )

        local_timestamps = [
            match.get("lastUpdateDateTime")
            for match in matches
            if match.get("lastUpdateDateTime")
        ]

        local_latest = max(local_timestamps, default=None)

        api_timestamp = get_last_changed_date(
            league, season, matchday
        )

        if not isinstance(api_timestamp, str):
            raise ValueError(
                f"Invalid API timestamp for "
                f"{league} {season}, matchday {matchday}: "
                f"{api_timestamp}"
            )

        if not unfinished and api_timestamp == local_latest:
            print(
                f"Unchanged: {league.upper()} {season}, "
                f"matchday {matchday}"
            )
            continue

        remote_matches = get_matchday_matches(
            league, season, matchday
        )

        if not isinstance(remote_matches, list) or not remote_matches:
            raise ValueError(
                f"No valid API matches for "
                f"{league} {season}, matchday {matchday}"
            )

        remote_ids = set()

        for match in remote_matches:
            match_id = match.get("matchID")

            if match_id is None:
                raise ValueError(
                    "API returned a match without matchID."
                )

            if match_id in remote_ids:
                raise ValueError(
                    f"Duplicate API match ID: {match_id}"
                )

            remote_ids.add(match_id)

            remote_matchday = (
                match.get("group") or {}
            ).get("groupOrderID")

            if remote_matchday != matchday:
                raise ValueError(
                    f"Unexpected matchday in API response: "
                    f"{remote_matchday}"
                )

            updated_matches[match_id] = match
            changed_match_ids.add(match_id)

        changed_matchdays += 1
        changed_records += len(remote_matches)

        print(
            f"Refreshed {league.upper()} {season}, "
            f"matchday {matchday}: "
            f"{len(remote_matches)} matches"
        )

    changed_matches = [
        updated_matches[match_id]
        for match_id in sorted(changed_match_ids)
    ]

    return (
        list(updated_matches.values()),
        changed_matchdays,
        changed_records,
        changed_matches
    )


def refresh_raw_data():
    """Refresh active seasons and return changed match records."""

    total_matchdays = 0
    total_records = 0
    all_changed_matches = []

    for league in ["bl1", "bl2"]:

        files = sorted(
            RAW_DATA_DIR.glob(
                f"{league}_[0-9][0-9][0-9][0-9].json"
            )
        )

        for file_path in files:

            season = int(file_path.stem.split("_")[1])

            with open(file_path, "r", encoding="utf-8") as file:
                local_matches = json.load(file)

            if not isinstance(local_matches, list):
                raise ValueError(
                    f"Invalid raw data file: {file_path}"
                )

            if not any(
                not match.get("matchIsFinished", False)
                for match in local_matches
            ):
                print(
                    f"Skipping completed historical season: "
                    f"{league.upper()} {season}"
                )
                continue

            print(f"\nChecking {league.upper()} {season}...")

            (
                refreshed,
                changed_days,
                changed_rows,
                changed_matches
            ) = refresh_matchday_file(
                league, season, local_matches
            )

            if changed_days:
                temporary_file = file_path.with_suffix(".json.tmp")

                with open(
                    temporary_file, "w", encoding="utf-8"
                ) as file:
                    json.dump(
                        refreshed,
                        file,
                        ensure_ascii=False,
                        indent=2
                    )

                temporary_file.replace(file_path)

            total_matchdays += changed_days
            total_records += changed_rows
            all_changed_matches.extend(changed_matches)

    print("\n========== INCREMENTAL REFRESH SUMMARY ==========")
    print("Updated matchdays:", total_matchdays)
    print("Refreshed API records:", total_records)
    print("Changed match records:", len(all_changed_matches))

    return all_changed_matches, total_matchdays, total_records


if __name__ == "__main__":
    refresh_raw_data()
