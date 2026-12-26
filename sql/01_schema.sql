--
-- PostgreSQL database dump
--

\restrict Z1Y8Z5qgydGxIAq4vTb8B9CbXldatrcndEyZGhAgDmNWxrmcTmBfwLFv5x5HhiT

-- Dumped from database version 17.12
-- Dumped by pg_dump version 17.12

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: dim_league; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_league (
    league_shortcut character varying(10) NOT NULL,
    league_name character varying(100) NOT NULL
);


--
-- Name: dim_team; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_team (
    team_id integer NOT NULL,
    team_name character varying(100) NOT NULL,
    short_name character varying(50),
    icon_url character varying(300)
);


--
-- Name: dim_venue; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_venue (
    venue_id integer NOT NULL,
    stadium character varying(150),
    city character varying(100)
);


--
-- Name: dim_venue_venue_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_venue_venue_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_venue_venue_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_venue_venue_id_seq OWNED BY public.dim_venue.venue_id;


--
-- Name: dq_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dq_results (
    dq_id bigint NOT NULL,
    run_id bigint,
    rule_name character varying(150) NOT NULL,
    severity character varying(20) NOT NULL,
    status character varying(10) NOT NULL,
    failed_records integer DEFAULT 0,
    details text,
    checked_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: dq_results_dq_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dq_results_dq_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dq_results_dq_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dq_results_dq_id_seq OWNED BY public.dq_results.dq_id;


--
-- Name: elo_rating; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.elo_rating (
    team_id integer NOT NULL,
    match_id integer NOT NULL,
    rating_before numeric(7,2) NOT NULL,
    rating_after numeric(7,2) NOT NULL,
    k_factor numeric(5,2) NOT NULL
);


--
-- Name: etl_run_log; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.etl_run_log (
    run_id bigint NOT NULL,
    pipeline_name character varying(100) NOT NULL,
    start_time timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    end_time timestamp without time zone,
    status character varying(20) NOT NULL,
    rows_processed integer DEFAULT 0,
    error_message text
);


--
-- Name: etl_run_log_run_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.etl_run_log_run_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: etl_run_log_run_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.etl_run_log_run_id_seq OWNED BY public.etl_run_log.run_id;


--
-- Name: fact_goal; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.fact_goal (
    goal_id integer NOT NULL,
    match_id integer NOT NULL,
    minute smallint,
    scorer_id integer,
    scorer_name character varying(100),
    score_home_after smallint,
    score_away_after smallint,
    is_penalty boolean NOT NULL,
    is_own_goal boolean NOT NULL,
    is_overtime boolean NOT NULL
);


--
-- Name: fact_match; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.fact_match (
    match_id integer NOT NULL,
    league_shortcut character varying(10) NOT NULL,
    season_start_year smallint NOT NULL,
    matchday smallint NOT NULL,
    kickoff_utc timestamp with time zone NOT NULL,
    home_team_id integer NOT NULL,
    away_team_id integer NOT NULL,
    home_goals_ht smallint,
    away_goals_ht smallint,
    home_goals_ft smallint,
    away_goals_ft smallint,
    is_finished boolean NOT NULL,
    attendance integer,
    venue_id integer,
    last_update_source timestamp without time zone,
    CONSTRAINT chk_different_teams CHECK ((home_team_id <> away_team_id))
);


--
-- Name: sim_results; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.sim_results (
    league_shortcut character varying(10) NOT NULL,
    season_start_year smallint NOT NULL,
    as_of_matchday smallint NOT NULL,
    team_id integer NOT NULL,
    expected_points numeric(5,1) NOT NULL,
    p_title numeric(5,4) NOT NULL,
    p_top4 numeric(5,4) NOT NULL,
    p_relegation numeric(5,4) NOT NULL,
    n_sims integer NOT NULL,
    run_at timestamp with time zone NOT NULL
);


--
-- Name: table_validation; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.table_validation (
    league_shortcut character varying(10) NOT NULL,
    season_start_year smallint NOT NULL,
    team_id integer NOT NULL,
    official_points integer NOT NULL,
    computed_points integer NOT NULL,
    points_diff integer NOT NULL
);


--
-- Name: dq_results dq_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dq_results ALTER COLUMN dq_id SET DEFAULT nextval('public.dq_results_dq_id_seq'::regclass);


--
-- Name: etl_run_log run_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_run_log ALTER COLUMN run_id SET DEFAULT nextval('public.etl_run_log_run_id_seq'::regclass);


--
-- Name: dim_league dim_league_league_code_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_league
    ADD CONSTRAINT dim_league_league_code_key UNIQUE (league_shortcut);


--
-- Name: dim_league dim_league_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_league
    ADD CONSTRAINT dim_league_pkey PRIMARY KEY (league_shortcut);


--
-- Name: dim_team dim_team_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_team
    ADD CONSTRAINT dim_team_pkey PRIMARY KEY (team_id);


--
-- Name: dim_venue dim_venue_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_venue
    ADD CONSTRAINT dim_venue_pkey PRIMARY KEY (venue_id);


--
-- Name: dq_results dq_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dq_results
    ADD CONSTRAINT dq_results_pkey PRIMARY KEY (dq_id);


--
-- Name: elo_rating elo_rating_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.elo_rating
    ADD CONSTRAINT elo_rating_pkey PRIMARY KEY (team_id, match_id);


--
-- Name: etl_run_log etl_run_log_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_run_log
    ADD CONSTRAINT etl_run_log_pkey PRIMARY KEY (run_id);


--
-- Name: fact_goal fact_goal_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_goal
    ADD CONSTRAINT fact_goal_pkey PRIMARY KEY (goal_id);


--
-- Name: fact_match fact_match_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_match
    ADD CONSTRAINT fact_match_pkey PRIMARY KEY (match_id);


--
-- Name: sim_results sim_results_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sim_results
    ADD CONSTRAINT sim_results_pkey PRIMARY KEY (league_shortcut, season_start_year, as_of_matchday, team_id);


--
-- Name: table_validation table_validation_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.table_validation
    ADD CONSTRAINT table_validation_pkey PRIMARY KEY (league_shortcut, season_start_year, team_id);


--
-- Name: idx_fact_goal_match_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_fact_goal_match_id ON public.fact_goal USING btree (match_id);


--
-- Name: idx_fact_match_league_season; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_fact_match_league_season ON public.fact_match USING btree (league_shortcut, season_start_year);


--
-- Name: dq_results dq_results_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dq_results
    ADD CONSTRAINT dq_results_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.etl_run_log(run_id);


--
-- Name: elo_rating elo_rating_match_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.elo_rating
    ADD CONSTRAINT elo_rating_match_id_fkey FOREIGN KEY (match_id) REFERENCES public.fact_match(match_id);


--
-- Name: elo_rating elo_rating_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.elo_rating
    ADD CONSTRAINT elo_rating_team_id_fkey FOREIGN KEY (team_id) REFERENCES public.dim_team(team_id);


--
-- Name: fact_goal fact_goal_match_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_goal
    ADD CONSTRAINT fact_goal_match_id_fkey FOREIGN KEY (match_id) REFERENCES public.fact_match(match_id);


--
-- Name: fact_match fact_match_away_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_match
    ADD CONSTRAINT fact_match_away_team_id_fkey FOREIGN KEY (away_team_id) REFERENCES public.dim_team(team_id);


--
-- Name: fact_match fact_match_home_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_match
    ADD CONSTRAINT fact_match_home_team_id_fkey FOREIGN KEY (home_team_id) REFERENCES public.dim_team(team_id);


--
-- Name: fact_match fact_match_league_shortcut_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_match
    ADD CONSTRAINT fact_match_league_shortcut_fkey FOREIGN KEY (league_shortcut) REFERENCES public.dim_league(league_shortcut);


--
-- Name: fact_match fact_match_venue_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_match
    ADD CONSTRAINT fact_match_venue_id_fkey FOREIGN KEY (venue_id) REFERENCES public.dim_venue(venue_id);


--
-- Name: sim_results sim_results_league_shortcut_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sim_results
    ADD CONSTRAINT sim_results_league_shortcut_fkey FOREIGN KEY (league_shortcut) REFERENCES public.dim_league(league_shortcut);


--
-- Name: sim_results sim_results_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sim_results
    ADD CONSTRAINT sim_results_team_id_fkey FOREIGN KEY (team_id) REFERENCES public.dim_team(team_id);


--
-- Name: table_validation table_validation_league_shortcut_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.table_validation
    ADD CONSTRAINT table_validation_league_shortcut_fkey FOREIGN KEY (league_shortcut) REFERENCES public.dim_league(league_shortcut);


--
-- Name: table_validation table_validation_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.table_validation
    ADD CONSTRAINT table_validation_team_id_fkey FOREIGN KEY (team_id) REFERENCES public.dim_team(team_id);


--
-- PostgreSQL database dump complete
--

\unrestrict Z1Y8Z5qgydGxIAq4vTb8B9CbXldatrcndEyZGhAgDmNWxrmcTmBfwLFv5x5HhiT

