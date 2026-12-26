
# Bundesliga Match Intelligence - Data Dictionary

## 1. dim_league

Stores Bundesliga league information.

| Column | Data Type | Key | Description |
|---|---|---|---|
| league_shortcut | varchar | PK | Unique league identifier (BL1 or BL2). |
| league_name | varchar | - | Full league name. |

## 2. dim_team

Stores team details.

| Column | Data Type | Key | Description |
|---|---|---|---|
| team_id | integer | PK | Unique team identifier. |
| team_name | varchar | - | Full team name. |
| short_name | varchar | - | Short team name. |
| icon_url | varchar | - | Team icon URL. |

## 3. dim_venue

Stores stadium and venue information.

| Column | Data Type | Key | Description |
|---|---|---|---|
| venue_id | integer | PK | Unique venue identifier. |
| stadium | varchar | - | Stadium name. |
| city | varchar | - | City where the stadium is located. |

## 4. fact_match

Stores match-level information, including teams, scores, dates, and venues.

| Column | Data Type | Key | Description |
|---|---|---|---|
| match_id | integer | PK | Unique match identifier. |
| league_shortcut | varchar | FK | References dim_league.league_shortcut. |
| season_start_year | smallint | - | Starting year of the season. |
| matchday | smallint | - | Matchday number. |
| kickoff_utc | timestamp with time zone | - | Match kickoff timestamp. |
| home_team_id | integer | FK | References dim_team.team_id for the home team. |
| away_team_id | integer | FK | References dim_team.team_id for the away team. |
| home_goals_ht | smallint | - | Home team's half-time goals. |
| away_goals_ht | smallint | - | Away team's half-time goals. |
| home_goals_ft | smallint | - | Home team's full-time goals. |
| away_goals_ft | smallint | - | Away team's full-time goals. |
| is_finished | boolean | - | Indicates whether the match is finished. |
| attendance | integer | - | Match attendance. |
| venue_id | integer | FK | References dim_venue.venue_id. |
| last_update_source | timestamp without time zone | - | Source's last update timestamp. |

## 5. fact_goal

Stores individual goal events recorded during matches.

| Column | Data Type | Key | Description |
|---|---|---|---|
| goal_id | integer | PK | Unique goal identifier. |
| match_id | integer | FK | References fact_match.match_id. |
| minute | smallint | - | Match minute of the goal. |
| scorer_id | integer | - | Scorer's source identifier. |
| scorer_name | varchar | - | Name of the scorer. |
| score_home_after | smallint | - | Home score after the goal. |
| score_away_after | smallint | - | Away score after the goal. |
| is_penalty | boolean | - | Indicates a penalty goal. |
| is_own_goal | boolean | - | Indicates an own goal. |
| is_overtime | boolean | - | Indicates an overtime goal. |

## 6. elo_rating

Stores team Elo ratings before and after each match.

| Column | Data Type | Key | Description |
|---|---|---|---|
| team_id | integer | PK, FK | References dim_team.team_id. |
| match_id | integer | PK, FK | References fact_match.match_id. |
| rating_before | numeric | - | Team rating before the match. |
| rating_after | numeric | - | Team rating after the match. |
| k_factor | numeric | - | Elo adjustment factor. |

**Primary key:** (team_id, match_id)

## 7. sim_results

Stores Monte Carlo season simulation results.

| Column | Data Type | Key | Description |
|---|---|---|---|
| league_shortcut | varchar | PK, FK | References dim_league.league_shortcut. |
| season_start_year | smallint | PK | Season starting year. |
| as_of_matchday | smallint | PK | Matchday at which the simulation is calculated. |
| team_id | integer | PK, FK | References dim_team.team_id. |
| expected_points | numeric | - | Expected final points. |
| p_title | numeric | - | Probability of winning the title. |
| p_top4 | numeric | - | Probability of finishing in the top four. |
| p_relegation | numeric | - | Probability of relegation. |
| n_sims | integer | - | Number of simulations performed. |
| run_at | timestamp with time zone | - | Simulation execution timestamp. |

**Primary key:** (league_shortcut, season_start_year, as_of_matchday, team_id)

## 8. table_validation

Compares official league table points with independently calculated points.

| Column | Data Type | Key | Description |
|---|---|---|---|
| league_shortcut | varchar | PK, FK | References dim_league.league_shortcut. |
| season_start_year | smallint | PK | Season starting year. |
| team_id | integer | PK, FK | References dim_team.team_id. |
| official_points | integer | - | Points reported by the official table. |
| computed_points | integer | - | Points calculated from match results. |
| points_diff | integer | - | Difference between official and calculated points. |

**Primary key:** (league_shortcut, season_start_year, team_id)

## 9. etl_run_log

Tracks ETL pipeline execution.

| Column | Data Type | Key | Description |
|---|---|---|---|
| run_id | bigint | PK | Unique pipeline run identifier. |
| pipeline_name | varchar | - | Name of the executed pipeline. |
| start_time | timestamp without time zone | - | Pipeline start time. |
| end_time | timestamp without time zone | - | Pipeline completion time. |
| status | varchar | - | Execution status. |
| rows_processed | integer | - | Number of processed rows. |
| error_message | text | - | Error details, if any. |

## 10. dq_results

Stores data-quality validation results for each ETL run.

| Column | Data Type | Key | Description |
|---|---|---|---|
| dq_id | bigint | PK | Unique data-quality result identifier. |
| run_id | bigint | FK | References etl_run_log.run_id. |
| rule_name | varchar | - | Name of the validation rule. |
| severity | varchar | - | Rule severity, such as ERROR or WARNING. |
| status | varchar | - | Validation result status. |
| failed_records | integer | - | Number of records that failed. |
| details | text | - | Validation details. |
| checked_at | timestamp without time zone | - | Validation timestamp. |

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

