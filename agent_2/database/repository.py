
import os
import psycopg

from psycopg.types.json import Jsonb


def get_connection():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise ValueError("DATABASE_URL est absente.")

    return psycopg.connect(database_url)


def create_table():

    query = """
    CREATE TABLE IF NOT EXISTS emergency_reports (
        id SERIAL PRIMARY KEY,
        conversation_id VARCHAR(100) UNIQUE NOT NULL,
        incident_type VARCHAR(100),
        report TEXT NOT NULL,
        analysis JSONB,
        emergency_data JSONB,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """

    with get_connection() as connection:
        connection.execute(query)


def save_emergency_report(
    emergency_data: dict,
    analysis: dict,
    report: str
):

    query = """
    INSERT INTO emergency_reports (
        conversation_id,
        incident_type,
        report,
        analysis,
        emergency_data
    )
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (conversation_id)
    DO UPDATE SET
        incident_type = EXCLUDED.incident_type,
        report = EXCLUDED.report,
        analysis = EXCLUDED.analysis,
        emergency_data = EXCLUDED.emergency_data;
    """

    with get_connection() as connection:
        connection.execute(
            query,
            (
                emergency_data["conversation_id"],
                emergency_data["incident"]["type"],
                report,
                Jsonb(analysis),
                Jsonb(emergency_data)
            )
        )


def get_report(conversation_id: str):

    query = """
    SELECT conversation_id, incident_type, report, created_at
    FROM emergency_reports
    WHERE conversation_id = %s;
    """

    with get_connection() as connection:
        return connection.execute(
            query,
            (conversation_id,)
        ).fetchone()
