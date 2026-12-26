
# Bundesliga Match Intelligence â€” Data Dictionary

## 1. dim_league

Stores Bundesliga league information.

| Column | Data Type | Key | Description |
|---|---|---|---|
| league_shortcut | varchar | PK | Unique league identifier (BL1 or BL2). |
| league_name | varchar | â€” | Full league name. |

## 2. dim_team

Stores team details.

| Column | Data Type | Key | Description |
|---|---|---|---|
| team_id | integer | PK | Unique team identifier. |
| team_name | varchar | â€” | Full team name. |
| short_name | varchar | â€” | Short team name. |
| icon_url | varchar | â€” | Team icon URL. |

## 3. dim_venue

Stores stadium and venue information.

| Column | Data Type | Key | Description |
|---|---|---|---|
| venue_id | integer | PK | Unique venue identifier. |
| stadium | varchar | â€” | Stadium name. |
| city | varchar | â€” | City where the stadium is located. |

## 4. fact_match

Stores match-level information, including teams, scores, dates, and venues.

| Column | Data Type | Key | Description |
|---|---|---|---|
| match_id | integer | PK | Unique match identifier. |
| league_shortcut | varchar | FK | References dim_league.league_shortcut. |
| season_start_year | smallint | â€” | Starting year of the season. |
| matchday | smallint | â€” | Matchday number. |
| kickoff_utc | timestamp with time zone | â€” | Match kickoff timestamp. |
| home_team_id | integer | FK | References dim_team.team_id for the home team. |
| away_team_id | integer | FK | References dim_team.team_id for the away team. |
| home_goals_ht | smallint | â€” | Home team's half-time goals. |
| away_goals_ht | smallint | â€” | Away team's half-time goals. |
| home_goals_ft | smallint | â€” | Home team's full-time goals. |
| away_goals_ft | smallint | â€” | Away team's full-time goals. |
| is_finished | boolean | â€” | Indicates whether the match is finished. |
| attendance | integer | â€” | Match attendance. |
| venue_id | integer | FK | References dim_venue.venue_id. |
| last_update_source | timestamp without time zone | â€” | Source's last update timestamp. |

## 5. fact_goal

Stores individual goal events recorded during matches.

| Column | Data Type | Key | Description |
|---|---|---|---|
| goal_id | integer | PK | Unique goal identifier. |
| match_id | integer | FK | References fact_match.match_id. |
| minute | smallint | â€” | Match minute of the goal. |
| scorer_id | integer | â€” | Scorer's source identifier. |
| scorer_name | varchar | â€” | Name of the scorer. |
| score_home_after | smallint | â€” | Home score after the goal. |
| score_away_after | smallint | â€” | Away score after the goal. |
| is_penalty | boolean | â€” | Indicates a penalty goal. |
| is_own_goal | boolean | â€” | Indicates an own goal. |
| is_overtime | boolean | â€” | Indicates an overtime goal. |

## 6. elo_rating

Stores team Elo ratings before and after each match.

| Column | Data Type | Key | Description |
|---|---|---|---|
| team_id | integer | PK, FK | References dim_team.team_id. |
| match_id | integer | PK, FK | References fact_match.match_id. |
| rating_before | numeric | â€” | Team rating before the match. |
| rating_after | numeric | â€” | Team rating after the match. |
| k_factor | numeric | â€” | Elo adjustment factor. |

**Primary key:** (team_id, match_id)

## 7. sim_results

Stores Monte Carlo season simulation results.

| Column | Data Type | Key | Description |
|---|---|---|---|
| league_shortcut | varchar | PK, FK | References dim_league.league_shortcut. |
| season_start_year | smallint | PK | Season starting year. |
| as_of_matchday | smallint | PK | Matchday at which the simulation is calculated. |
| team_id | integer | PK, FK | References dim_team.team_id. |
| expected_points | numeric | â€” | Expected final points. |
| p_title | numeric | â€” | Probability of winning the title. |
| p_top4 | numeric | â€” | Probability of finishing in the top four. |
| p_relegation | numeric | â€” | Probability of relegation. |
| n_sims | integer | â€” | Number of simulations performed. |
| run_at | timestamp with time zone | â€” | Simulation execution timestamp. |

**Primary key:** (league_shortcut, season_start_year, as_of_matchday, team_id)

## 8. table_validation

Compares official league table points with independently calculated points.

| Column | Data Type | Key | Description |
|---|---|---|---|
| league_shortcut | varchar | PK, FK | References dim_league.league_shortcut. |
| season_start_year | smallint | PK | Season starting year. |
| team_id | integer | PK, FK | References dim_team.team_id. |
| official_points | integer | â€” | Points reported by the official table. |
| computed_points | integer | â€” | Points calculated from match results. |
| points_diff | integer | â€” | Difference between official and calculated points. |

**Primary key:** (league_shortcut, season_start_year, team_id)

## 9. etl_run_log

Tracks ETL pipeline execution.

| Column | Data Type | Key | Description |
|---|---|---|---|
| run_id | bigint | PK | Unique pipeline run identifier. |
| pipeline_name | varchar | â€” | Name of the executed pipeline. |
| start_time | timestamp without time zone | â€” | Pipeline start time. |
| end_time | timestamp without time zone | â€” | Pipeline completion time. |
| status | varchar | â€” | Execution status. |
| rows_processed | integer | â€” | Number of processed rows. |
| error_message | text | â€” | Error details, if any. |

## 10. dq_results

Stores data-quality validation results for each ETL run.

| Column | Data Type | Key | Description |
|---|---|---|---|
| dq_id | bigint | PK | Unique data-quality result identifier. |
| run_id | bigint | FK | References etl_run_log.run_id. |
| rule_name | varchar | â€” | Name of the validation rule. |
| severity | varchar | â€” | Rule severity, such as ERROR or WARNING. |
| status | varchar | â€” | Validation result status. |
| failed_records | integer | â€” | Number of records that failed. |
| details | text | â€” | Validation details. |
| checked_at | timestamp without time zone | â€” | Validation timestamp. |

---

## Database Relationship Summary

- One league can have many matches.
- One team can appear in many matches as a home or away team.
- One venue can host many matches.
- One match can contain multiple goal records.
- Elo ratings connect teams to their match history.
- Simulation results store predicted outcomes for teams within a league and season.
- Table validation compares official and calculated points for each team.
- Each ETL run can have multiple associated data-quality results.

**Total tables:** 10

