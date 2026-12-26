"""PostgreSQL setup for a dedicated DataGuard database."""
import random

import psycopg
from psycopg.rows import dict_row

from scripts.seed_demo import build_rejections, build_students


def connect(url):
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=15, prepare_threshold=None)


def initialize(url, demo=False):
    with connect(url) as db:
        # Serialize first boot across overlapping deployments.
        db.execute("SELECT pg_advisory_xact_lock(18418302)")
        db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id BIGINT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL
            )
        """)
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS students_email_ci ON students (lower(email))")
        db.execute("CREATE INDEX IF NOT EXISTS students_name_ci ON students (lower(name))")
        db.execute("""
            CREATE TABLE IF NOT EXISTS rejected_records (
                id BIGSERIAL PRIMARY KEY,
                student_id BIGINT,
                email TEXT,
                reason TEXT NOT NULL,
                rejected_at TIMESTAMP DEFAULT (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
            )
        """)
        if not demo or db.execute("SELECT 1 FROM students LIMIT 1").fetchone():
            return
        if db.execute("SELECT 1 FROM rejected_records LIMIT 1").fetchone():
            return
        rng = random.Random(42)
        students = build_students(rng)
        with db.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO students (student_id, name, email) VALUES (%s, %s, %s)", students
            )
            cursor.executemany(
                """INSERT INTO rejected_records (student_id, email, reason, rejected_at)
                   VALUES (%s, %s, %s, %s)""", build_rejections(rng, students)
            )
