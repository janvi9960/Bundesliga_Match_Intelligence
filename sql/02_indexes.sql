-- Bundesliga Match Intelligence
-- Secondary Database Indexes
-- PostgreSQL

-- Speeds up filtering matches by league and season.
CREATE INDEX IF NOT EXISTS idx_fact_match_league_season
ON public.fact_match (league_shortcut, season_start_year);

-- Speeds up retrieving goals belonging to a match.
CREATE INDEX IF NOT EXISTS idx_fact_goal_match_id
ON public.fact_goal (match_id);

-- Primary-key indexes are created automatically
-- by PostgreSQL when primary-key constraints are defined.
