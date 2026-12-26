import psycopg2
from getpass import getpass

def main():
    password = getpass("Enter PostgreSQL password: ")

    connection = psycopg2.connect(
        host="localhost",
        database="bundesliga_intelligence",
        user="postgres",
        password=password
    )

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            COUNT(*) AS total_matches,
            COUNT(DISTINCT match_id) AS unique_matches,
            COUNT(DISTINCT league_shortcut) AS leagues,
            COUNT(DISTINCT season_start_year) AS seasons
        FROM fact_match
        WHERE is_finished = TRUE;
    """)

    print("MATCH DATA VERIFICATION")
    print(cursor.fetchone())

    cursor.close()
    connection.close()


if __name__ == "__main__":
    main()