def transform_goals(match):
    """
    Extract goal-level records from one raw match.
    Preserve missing API values as None.
    """

    goals = match.get("goals") or []

    team1 = match.get("team1") or {}
    team2 = match.get("team2") or {}

    transformed_goals = []

    for goal in goals:

        scoring_team_id = goal.get("scoringTeamId")

        # Identify scoring team when API provides its ID
        if scoring_team_id == team1.get("teamId"):
            scoring_team = team1.get("teamName")
        elif scoring_team_id == team2.get("teamId"):
            scoring_team = team2.get("teamName")
        else:
            scoring_team = None

        transformed_goals.append({
            "goal_id": goal.get("goalID"),
            "match_id": match.get("matchID"),
            "league": match.get("leagueShortcut"),
            "season": match.get("leagueSeason"),

            "home_team": team1.get("teamName"),
            "away_team": team2.get("teamName"),

            "scoring_team_id": scoring_team_id,
            "scoring_team": scoring_team,

            "scorer_id": goal.get("goalGetterID"),
            "scorer_name": goal.get("goalGetterName"),

            "match_minute": goal.get("matchMinute"),

            "score_team1": goal.get("scoreTeam1"),
            "score_team2": goal.get("scoreTeam2"),

            "is_penalty": goal.get("isPenalty"),
            "is_own_goal": goal.get("isOwnGoal"),
            "is_overtime": goal.get("isOvertime"),

            "comment": goal.get("comment")
        })

    return transformed_goals
if __name__ == "__main__":

    import pandas as pd
    from pathlib import Path
    from extract_data import load_all_match_data

    # Load all raw matches
    raw_matches = load_all_match_data()

    # Transform all goal records
    all_goals = []

    for match in raw_matches:
        goals = transform_goals(match)
        all_goals.extend(goals)

    # Convert to DataFrame
    df = pd.DataFrame(all_goals)

    # Output directory
    BASE_DIR = Path(__file__).resolve().parents[2]
    OUTPUT_DIR = BASE_DIR / "outputs" / "processed"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save CSV
    output_file = OUTPUT_DIR / "goals.csv"
    df.to_csv(output_file, index=False, encoding="utf-8")

    print("\n========== GOAL TRANSFORMATION SUMMARY ==========")
    print("Total goal records:", len(df))
    print("Output file:", output_file)
    print("CSV saved successfully!")