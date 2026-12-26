
# Bundesliga Match Intelligence — Entity Relationship Diagram

This diagram represents the PostgreSQL database schema used in the Bundesliga Match Intelligence project.

```mermaid
erDiagram

    DIM_LEAGUE {
        varchar league_shortcut PK
        varchar league_name
    }

    DIM_TEAM {
        integer team_id PK
        varchar team_name
        varchar short_name
        varchar icon_url
    }

    DIM_VENUE {
        integer venue_id PK
        varchar stadium
        varchar city
    }

    FACT_MATCH {
        integer match_id PK
        varchar league_shortcut FK
        smallint season_start_year
        smallint matchday
        timestamptz kickoff_utc
        integer home_team_id FK
        integer away_team_id FK
        smallint home_goals_ht
        smallint away_goals_ht
        smallint home_goals_ft
        smallint away_goals_ft
        boolean is_finished
        integer attendance
        integer venue_id FK
        timestamp_without_time_zone last_update_source
    }

    FACT_GOAL {
        integer goal_id PK
        integer match_id FK
        smallint minute
        integer scorer_id
        varchar scorer_name
        smallint score_home_after
        smallint score_away_after
        boolean is_penalty
        boolean is_own_goal
        boolean is_overtime
    }

    ELO_RATING {
        integer team_id PK, FK
        integer match_id PK, FK
        numeric rating_before
        numeric rating_after
        numeric k_factor
    }

    SIM_RESULTS {
        varchar league_shortcut PK, FK
        smallint season_start_year PK
        smallint as_of_matchday PK
        integer team_id PK, FK
        numeric expected_points
        numeric p_title
        numeric p_top4
        numeric p_relegation
        integer n_sims
        timestamptz run_at
    }

    TABLE_VALIDATION {
        varchar league_shortcut PK, FK
        smallint season_start_year PK
        integer team_id PK, FK
        integer official_points
        integer computed_points
        integer points_diff
    }

    ETL_RUN_LOG {
        bigint run_id PK
        varchar pipeline_name
        timestamp_without_time_zone start_time
        timestamp_without_time_zone end_time
        varchar status
        integer rows_processed
        text error_message
    }

    DQ_RESULTS {
        bigint dq_id PK
        bigint run_id FK
        varchar rule_name
        varchar severity
        varchar status
        integer failed_records
        text details
        timestamp_without_time_zone checked_at
    }

    DIM_LEAGUE ||--o{ FACT_MATCH : contains
    DIM_TEAM ||--o{ FACT_MATCH : home_team
    DIM_TEAM ||--o{ FACT_MATCH : away_team
    DIM_VENUE ||--o{ FACT_MATCH : hosts

    FACT_MATCH ||--o{ FACT_GOAL : has
    DIM_TEAM ||--o{ ELO_RATING : receives
    FACT_MATCH ||--o{ ELO_RATING : updates

    DIM_LEAGUE ||--o{ SIM_RESULTS : includes
    DIM_TEAM ||--o{ SIM_RESULTS : receives

    DIM_LEAGUE ||--o{ TABLE_VALIDATION : checks
    DIM_TEAM ||--o{ TABLE_VALIDATION : checks

    ETL_RUN_LOG ||--o{ DQ_RESULTS : records
```

## Notes

- `PK` indicates a primary key.
- `FK` indicates a foreign key.
- `ELO_RATING`, `SIM_RESULTS`, and `TABLE_VALIDATION` use composite primary keys.
- `FACT_MATCH` stores match-level information.
- `FACT_GOAL` stores individual goal records.
- `ETL_RUN_LOG` and `DQ_RESULTS` track pipeline execution and data quality.
