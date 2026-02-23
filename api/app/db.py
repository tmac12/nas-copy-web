from contextlib import contextmanager
from typing import Iterator

import psycopg

from app.settings import DB_URL


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    with psycopg.connect(DB_URL) as conn:
        conn.autocommit = True
        yield conn


def init_db() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id UUID PRIMARY KEY,
                    status TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    selected_paths JSONB NOT NULL,
                    year TEXT NOT NULL,
                    project_name TEXT NOT NULL,
                    progress INTEGER NOT NULL DEFAULT 0,
                    log_tail TEXT NOT NULL DEFAULT '',
                    error TEXT,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS job_logs (
                    id BIGSERIAL PRIMARY KEY,
                    job_id UUID NOT NULL,
                    line TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
