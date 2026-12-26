
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psycopg2

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Bundesliga Match Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# STADIUM NIGHT COLOUR PALETTE
# =====================================================

BACKGROUND = "#101A24"
CARD = "#1B2B35"
GREEN = "#174B3A"
LIME = "#B9F36A"
TEXT = "#E8EDF0"
SECONDARY = "#B8C5CE"

BORDER = "#30434D"
DANGER = "#D96C62"
WHITE = "#FFFFFF"

# =====================================================
# CUSTOM CSS
# =====================================================

st.markdown(f"""
<style>

.stApp {{
    background-color: {BACKGROUND};
    color: {TEXT};
}}

header[data-testid="stHeader"] {{
    background-color: {BACKGROUND};
}}

[data-testid="stSidebar"] {{
    background-color: {GREEN};
    border-right: 1px solid {BORDER};
}}

[data-testid="stSidebar"] * {{
    color: {TEXT} !important;
}}

.main-title {{
    color: {LIME};
    font-size: 34px;
    font-weight: 800;
    letter-spacing: 0.5px;
}}

.subtitle {{
    color: {SECONDARY};
    font-size: 15px;
}}

.section-title {{
    color: {LIME};
    font-size: 23px;
    font-weight: 750;
    margin-top: 12px;
}}

.metric-card {{
    background-color: {CARD};
    padding: 22px;
    border-radius: 13px;
    border: 1px solid {BORDER};
    border-left: 5px solid {LIME};
    box-shadow: 0 4px 12px rgba(0,0,0,0.20);
    margin-bottom: 14px;
}}

.metric-label {{
    color: {SECONDARY};
    font-size: 14px;
    font-weight: 500;
}}

.metric-value {{
    color: {LIME};
    font-size: 30px;
    font-weight: 800;
    margin-top: 8px;
}}

.info-card {{
    background-color: {CARD};
    padding: 18px;
    border-radius: 12px;
    border: 1px solid {BORDER};
    margin-bottom: 12px;
}}

.info-title {{
    color: {LIME};
    font-size: 17px;
    font-weight: 700;
}}

.info-text {{
    color: {SECONDARY};
    font-size: 14px;
}}

div[data-testid="stMetric"] {{
    background-color: {CARD};
    padding: 18px;
    border-radius: 12px;
    border: 1px solid {BORDER};
    border-left: 4px solid {LIME};
}}

div[data-testid="stMetricLabel"] {{
    color: {SECONDARY} !important;
}}

div[data-testid="stMetricValue"] {{
    color: {LIME} !important;
}}

.stButton button {{
    background-color: {GREEN};
    color: {TEXT};
    border: 1px solid {LIME};
    border-radius: 8px;
    font-weight: 600;
}}

.stButton button:hover {{
    background-color: {LIME};
    color: {BACKGROUND};
}}

hr {{
    border-color: {BORDER};
}}

.stSelectbox label,
.stRadio label {{
    color: {TEXT} !important;
}}

[data-testid="stAlert"] {{
    background-color: {CARD};
    color: {TEXT};
    border: 1px solid {BORDER};
}}

</style>
""", unsafe_allow_html=True)


# =====================================================
# HEADER
# =====================================================

st.markdown(
    '<div class="main-title">⚽ BUNDESLIGA MATCH INTELLIGENCE</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Historical Football Analytics | Bundesliga 1 & 2 | 2010–2025'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div style="
        color: #B8C5CE;
        font-size: 14px;
        margin-top: 10px;
        line-height: 1.7;
    ">
        An interactive football intelligence platform combining
        PostgreSQL analytics, Elo rating models, match performance
        analysis and Monte Carlo season simulations.
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown("---")


# =====================================================
# SIDEBAR NAVIGATION
# =====================================================

st.sidebar.markdown("## ⚽ BUNDESLIGA")
st.sidebar.markdown("### MATCH INTELLIGENCE")

st.sidebar.markdown("---")

st.sidebar.markdown("**DASHBOARD NAVIGATION**")

page = st.sidebar.radio(
    "SELECT MODULE",
    [
        "Overview",
        "Season Simulation",
        "Elo Ratings",
        "Match Analysis"
    ],
    key="main_navigation"
)

st.sidebar.markdown("---")

st.sidebar.markdown("**PROJECT INFORMATION**")

st.sidebar.caption("DATA SOURCE")
st.sidebar.write("OpenLigaDB")

st.sidebar.caption("COMPETITIONS")
st.sidebar.write("Bundesliga 1 & 2")

st.sidebar.caption("DATA COVERAGE")
st.sidebar.write("2010 – 2025")

st.sidebar.markdown("---")

st.sidebar.markdown(
    """
    <div style="
        color: #B8C5CE;
        font-size: 12px;
        line-height: 1.7;
    ">
        Built with Python, PostgreSQL,
        Streamlit and Plotly.
        <br><br>
        Historical Football Analytics
    </div>
    """,
    unsafe_allow_html=True
)


# =====================================================
# OVERVIEW PAGE
# =====================================================

if page == "Overview":

    from dashboard.data_loader import load_overview_stats

    st.markdown(
        '<div class="section-title">PROJECT OVERVIEW</div>',
        unsafe_allow_html=True
    )

    st.write(
        "A comprehensive football analytics platform exploring "
        "16 seasons of Bundesliga 1 and Bundesliga 2 historical data."
    )

    try:
        stats = load_overview_stats()

        # =========================================
        # KEY STATISTICS
        # =========================================

        st.markdown("### KEY STATISTICS")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="TOTAL MATCHES",
                value=f"{int(stats['total_matches']):,}",
                help="Total Bundesliga 1 and Bundesliga 2 matches."
            )

        with col2:
            st.metric(
                label="TOTAL TEAMS",
                value=f"{int(stats['total_teams']):,}",
                help="Unique teams recorded across both leagues."
            )

        with col3:
            st.metric(
                label="TOTAL GOALS",
                value=f"{int(stats['total_goals']):,}",
                help="Total goals recorded in finished matches."
            )

        with col4:
            st.metric(
                label="SEASONS COVERED",
                value=f"{int(stats['total_seasons']):,}",
                help="Historical coverage from 2010 to 2025."
            )

        st.markdown("---")

        # =========================================
        # MATCH INSIGHTS
        # =========================================

        st.markdown(
            '<div class="section-title">MATCH INSIGHTS</div>',
            unsafe_allow_html=True
        )

        col1, col2 = st.columns(2)

        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">HOME WIN PERCENTAGE</div>
                <div class="metric-value">
                    {stats['home_win_percentage']:.2f}%
                </div>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">AVERAGE GOALS PER MATCH</div>
                <div class="metric-value">
                    {stats['goals_per_match']:.2f}
                </div>
            </div>
            """, unsafe_allow_html=True)

    except Exception as e:
        st.error(f"Unable to load overview statistics: {e}")

    st.markdown("---")

    # =========================================
    # PROJECT MODULES
    # =========================================

    st.markdown(
        '<div class="section-title">PROJECT MODULES</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div class="info-card">
            <div class="info-title">01 | Season Simulation</div>
            <div class="info-text">
                Monte Carlo simulations to estimate league outcomes
                and team performance.
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="info-card">
            <div class="info-title">02 | Elo Rating System</div>
            <div class="info-text">
                Dynamic team strength calculations and historical
                Elo rankings.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="info-card">
            <div class="info-title">03 | Match Analysis</div>
            <div class="info-text">
                Goals, match outcomes, home advantage and
                team performance.
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="info-card">
            <div class="info-title">04 | PostgreSQL Analytics</div>
            <div class="info-text">
                Structured football database and advanced
                SQL analysis.
            </div>
        </div>
        """, unsafe_allow_html=True)



    # =====================================================
    # DATA QUALITY & METHODOLOGY
    # =====================================================

    st.markdown("---")

    st.markdown(
        '<div class="section-title">DATA QUALITY & METHODOLOGY</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <div class="info-card">
            <div class="info-title">DATA SOURCE & COVERAGE</div>
            <div class="info-text">
                Historical match data collected from OpenLigaDB,
                covering Bundesliga 1 and Bundesliga 2 from 2010 to 2025.
                The dataset contains 9,792 matches across 16 seasons.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            """
            <div class="info-card">
                <div class="info-title">DATA VALIDATION</div>
                <div class="info-text">
                    Duplicate checks, missing-value checks, score validation,
                    team consistency checks and official table comparisons
                    were performed during data preparation.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:
        st.markdown(
            """
            <div class="info-card">
                <div class="info-title">ELO RATING SYSTEM</div>
                <div class="info-text">
                    Team strength is estimated using a dynamic Elo rating
                    system. Ratings are updated chronologically after
                    completed matches.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    col3, col4 = st.columns(2)

    with col3:
        st.markdown(
            """
            <div class="info-card">
                <div class="info-title">SEASON SIMULATION</div>
                <div class="info-text">
                    Monte Carlo simulation runs 10,000 iterations
                    to estimate points, title chances, top-four chances
                    and relegation probabilities.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col4:
        st.markdown(
            """
            <div class="info-card">
                <div class="info-title">ANALYTICAL APPROACH</div>
                <div class="info-text">
                    Python, PostgreSQL, statistical analysis and
                    interactive visualizations are combined to explore
                    historical football performance and trends.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
         
    # =====================================================
    # PROJECT DISCLAIMER
    # =====================================================

    st.markdown("---")

    st.markdown(
        '<div class="section-title">PROJECT DISCLAIMER</div>',
        unsafe_allow_html=True
    )

    
    st.markdown(
        """
        ### IMPORTANT NOTES

        - Season simulation results are statistical projections based on historical performance and are not guaranteed outcomes.

        - Elo ratings represent estimated team strength and do not guarantee future match results.

        - Historical data may contain missing information, particularly for goal scorers, venues and selected match details.

        - All analysis is intended for educational and analytical purposes. OpenLigaDB is the project's historical data source.
        """
    )

        


# =====================================================
# SEASON SIMULATION PAGE
# =====================================================

elif page == "Season Simulation":

    from dashboard.data_loader import load_simulation_results

    st.markdown(
        '<div class="section-title">SEASON SIMULATION</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Explore Monte Carlo season projections using "
        "historical Elo ratings and goal-scoring patterns."
    )

    col1, col2 = st.columns(2)

    with col1:
        league_name = st.selectbox(
            "SELECT LEAGUE",
            ["Bundesliga 1", "Bundesliga 2"]
        )

    with col2:
        season = st.selectbox(
            "SELECT SEASON",
            [2025]
        )

    league_code = (
        "bl1" if league_name == "Bundesliga 1" else "bl2"
    )

    st.markdown("---")

    try:
        df = load_simulation_results(league_code, season)

        if df.empty:
            st.warning("No simulation results found for this selection.")

        else:
            st.markdown("### SIMULATION SUMMARY")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Teams", len(df))

            with col2:
                st.metric("Simulations", f"{int(df['n_sims'].iloc[0]):,}")

            with col3:
                st.metric("Projected Champion", df.iloc[0]["team_name"])

            st.markdown("---")

            st.markdown("### EXPECTED POINTS")

            fig = px.bar(
                df.sort_values("expected_points", ascending=True),
                x="expected_points",
                y="team_name",
                orientation="h",
                text="expected_points",
                color="expected_points",
                color_continuous_scale=["#174B3A", "#B9F36A"],
                labels={
                    "expected_points": "Expected Points",
                    "team_name": "Team"
                }
            )

            fig.update_layout(
                paper_bgcolor="#101A24",
                plot_bgcolor="#1B2B35",
                font_color="#E8EDF0",
                coloraxis_showscale=False,
                height=650
            )

            st.plotly_chart(fig, use_container_width=True)

            st.markdown("---")

            st.markdown("### TITLE, TOP 4 & RELEGATION PROBABILITIES")

            probability_df = df[
                ["team_name", "p_title", "p_top4", "p_relegation"]
            ].copy()

            probability_df = probability_df.rename(columns={
                "team_name": "Team",
                "p_title": "Title Probability",
                "p_top4": "Top 4 Probability",
                "p_relegation": "Relegation Probability"
            })

            for column in [
                "Title Probability",
                "Top 4 Probability",
                "Relegation Probability"
            ]:
                probability_df[column] = (
                    probability_df[column] * 100
                ).round(2)

            st.dataframe(
                probability_df,
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Probabilities are based on 10,000 preseason Monte Carlo "
                "simulations. They are projections, not final league results."
            )

    except Exception as e:
        st.error(f"Unable to load simulation results: {e}")


# =====================================================
# ELO RATINGS PAGE
# =====================================================

elif page == "Elo Ratings":

    from dashboard.data_loader import load_elo_data

    st.markdown(
        '<div class="section-title">ELO RATINGS</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Explore historical team strength and Elo rating performance."
    )

    col1, col2 = st.columns(2)

    with col1:
        league_name = st.selectbox(
            "SELECT LEAGUE",
            ["Bundesliga 1", "Bundesliga 2"],
            key="elo_league"
        )

    with col2:
        season = st.selectbox(
            "SELECT SEASON",
            list(range(2010, 2026)),
            index=15,
            key="elo_season"
        )

    league_code = (
        "bl1" if league_name == "Bundesliga 1" else "bl2"
    )

    st.markdown("---")

    try:
        df = load_elo_data(league_code, season)

        if df.empty:
            st.warning("No Elo records found for this selection.")

        else:
            df["kickoff_utc"] = pd.to_datetime(df["kickoff_utc"])

            latest_ratings = (
                df.sort_values("kickoff_utc")
                .groupby("team_name")
                .tail(1)
                .sort_values("rating_after", ascending=False)
                .reset_index(drop=True)
            )

            st.markdown("### ELO RATING SUMMARY")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Teams", latest_ratings["team_name"].nunique())

            with col2:
                st.metric("Matches", len(df) // 2)

            with col3:
                st.metric(
                    "Highest Elo",
                    f"{latest_ratings['rating_after'].max():.1f}"
                )

            with col4:
                st.metric(
                    "Average Elo",
                    f"{latest_ratings['rating_after'].mean():.1f}"
                )

            st.markdown("---")

            st.markdown("### TEAM ELO RANKINGS")

            ranking_df = latest_ratings[
                ["team_name", "rating_after"]
            ].copy()

            ranking_df.columns = ["Team", "Elo Rating"]

            ranking_df.insert(
                0,
                "Rank",
                range(1, len(ranking_df) + 1)
            )

            ranking_df["Elo Rating"] = (
                ranking_df["Elo Rating"].round(2)
            )

            st.dataframe(
                ranking_df,
                use_container_width=True,
                hide_index=True
            )

            st.markdown("---")

            st.markdown("### ELO RATING COMPARISON")

            selected_teams = st.multiselect(
                "SELECT TEAMS TO COMPARE",
                sorted(df["team_name"].unique()),
                default=latest_ratings.head(5)["team_name"].tolist()
            )

            if selected_teams:

                chart_df = df[
                    df["team_name"].isin(selected_teams)
                ].copy()

                fig = px.line(
                    chart_df,
                    x="kickoff_utc",
                    y="rating_after",
                    color="team_name",
                    markers=False,
                    labels={
                        "kickoff_utc": "Match Date",
                        "rating_after": "Elo Rating",
                        "team_name": "Team"
                    }
                )

                fig.update_layout(
                    paper_bgcolor="#101A24",
                    plot_bgcolor="#1B2B35",
                    font_color="#E8EDF0",
                    height=550,
                    hovermode="x unified"
                )

                fig.update_xaxes(showgrid=False)

                fig.update_yaxes(gridcolor="#344650")

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:
                st.info("Select at least one team to display the chart.")

            st.caption(
                "Elo ratings are calculated using match results, "
                "a K-factor of 36 and an 80-point home advantage. "
                "Ratings reflect the chronological match history."
            )

    except Exception as e:
        st.error(f"Unable to load Elo ratings: {e}")


# =====================================================
# MATCH ANALYSIS PAGE
# =====================================================

elif page == "Match Analysis":

    from dashboard.data_loader import load_match_analysis

    st.markdown(
        '<div class="section-title">MATCH ANALYSIS</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Explore match outcomes, scoring patterns "
        "and home advantage across Bundesliga seasons."
    )

    col1, col2 = st.columns(2)

    with col1:
        league_name = st.selectbox(
            "SELECT LEAGUE",
            ["Bundesliga 1", "Bundesliga 2"],
            key="analysis_league"
        )

    with col2:
        season = st.selectbox(
            "SELECT SEASON",
            list(range(2010, 2026)),
            index=15,
            key="analysis_season"
        )

    league_code = (
        "bl1" if league_name == "Bundesliga 1" else "bl2"
    )

    st.markdown("---")

    try:
        df = load_match_analysis(league_code, season)

        if df.empty:
            st.warning("No completed match data found.")

        else:
            total_matches = len(df)
            total_goals = int(df["total_goals"].sum())
            home_wins = int((df["result"] == "Home Win").sum())
            draws = int((df["result"] == "Draw").sum())
            away_wins = int((df["result"] == "Away Win").sum())

            st.markdown("### MATCH STATISTICS")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Matches", f"{total_matches:,}")

            with col2:
                st.metric("Total Goals", f"{total_goals:,}")

            with col3:
                st.metric(
                    "Goals / Match",
                    f"{total_goals / total_matches:.2f}"
                )

            with col4:
                st.metric(
                    "Home Win %",
                    f"{home_wins / total_matches * 100:.1f}%"
                )

            st.markdown("---")

            st.markdown("### MATCH OUTCOME DISTRIBUTION")

            outcome_df = pd.DataFrame({
                "Result": ["Home Win", "Draw", "Away Win"],
                "Matches": [home_wins, draws, away_wins]
            })

            fig = px.pie(
                outcome_df,
                names="Result",
                values="Matches",
                hole=0.55,
                title="Home Wins vs Draws vs Away Wins"
            )

            fig.update_layout(
                paper_bgcolor="#101A24",
                plot_bgcolor="#1B2B35",
                font_color="#E8EDF0",
                height=420
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.markdown("---")

            st.markdown("### GOAL-SCORING ANALYSIS")

            goals_by_matchday = (
                df.groupby("matchday", as_index=False)
                ["total_goals"].sum()
                .sort_values("matchday")
            )

            fig = px.bar(
                goals_by_matchday,
                x="matchday",
                y="total_goals",
                title="Total Goals by Matchday",
                labels={
                    "matchday": "Matchday",
                    "total_goals": "Total Goals"
                }
            )

            fig.update_layout(
                paper_bgcolor="#101A24",
                plot_bgcolor="#1B2B35",
                font_color="#E8EDF0",
                height=420
            )

            fig.update_xaxes(showgrid=False)
            fig.update_yaxes(gridcolor="#344650")

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.markdown("---")

            st.markdown("### HOME VS AWAY PERFORMANCE")

            performance_df = pd.DataFrame({
                "Performance": [
                    "Home Goals",
                    "Away Goals"
                ],
                "Goals": [
                    int(df["home_goals_ft"].sum()),
                    int(df["away_goals_ft"].sum())
                ]
            })

            fig = px.bar(
                performance_df,
                x="Performance",
                y="Goals",
                title="Home Goals vs Away Goals",
                text="Goals"
            )

            fig.update_layout(
                paper_bgcolor="#101A24",
                plot_bgcolor="#1B2B35",
                font_color="#E8EDF0",
                height=400,
                showlegend=False
            )

            fig.update_yaxes(gridcolor="#344650")

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.markdown("---")

            st.markdown("### MATCH RESULTS TABLE")

            display_df = df[
                [
                    "matchday",
                    "home_team",
                    "away_team",
                    "home_goals_ft",
                    "away_goals_ft",
                    "result"
                ]
            ].copy()

            display_df.columns = [
                "Matchday",
                "Home Team",
                "Away Team",
                "Home Goals",
                "Away Goals",
                "Result"
            ]

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

    except Exception as e:
        st.error(f"Unable to load match analysis: {e}")


# =====================================================
# FOOTER
# =====================================================

st.markdown("---")

st.markdown(
    f"""
    <div style="
        text-align:center;
        color:{SECONDARY};
        padding:18px;
        font-size:13px;
    ">
        ⚽ <b>BUNDESLIGA MATCH INTELLIGENCE</b>
        <br><br>
        Built with Python | PostgreSQL | Streamlit | Plotly
        <br>
        Historical Football Analytics | 2010–2025
    </div>
    """,
    unsafe_allow_html=True
)
