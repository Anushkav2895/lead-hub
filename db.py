import os

import psycopg
from psycopg.rows import dict_row

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS leads (
        id SERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
        phone TEXT NOT NULL, company TEXT NOT NULL, message TEXT NOT NULL,
        category TEXT NOT NULL, service TEXT NOT NULL, score INT NOT NULL,
        reasons TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new')""",
    """CREATE TABLE IF NOT EXISTS steps (
        id SERIAL PRIMARY KEY, lead_id INT NOT NULL REFERENCES leads(id),
        name TEXT NOT NULL, input TEXT NOT NULL, output TEXT NOT NULL,
        duration_ms REAL NOT NULL, created_at TIMESTAMPTZ DEFAULT now())""",
    """CREATE TABLE IF NOT EXISTS drafts (
        id SERIAL PRIMARY KEY, lead_id INT NOT NULL REFERENCES leads(id),
        body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
        follow_up_on DATE)""",
)


def connect() -> psycopg.Connection:
    """Open a database connection and make sure the tables exist."""
    url = os.getenv("DATABASE_URL") or os.getenv("STORAGE_DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set.")
    conn = psycopg.connect(url, row_factory=dict_row, prepare_threshold=None)
    for statement in SCHEMA:
        conn.execute(statement)
    return conn
