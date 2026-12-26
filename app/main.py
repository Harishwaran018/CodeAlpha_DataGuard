
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from pathlib import Path
import os
import sqlite3
import re

# Application configuration
app = FastAPI(
    title="Data Redundancy Removal System",
    description="Cloud-ready data validation and duplicate detection system",
    version="1.0"
)

# Database location
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "records.db"
HTML_PATH = BASE_DIR / "app" / "static" / "index.html"


DATABASE_URL = os.getenv("DATABASE_URL", "").strip()


# Database connection
def get_connection():
    if DATABASE_URL:
        from .cloud import connect
        return connect(DATABASE_URL)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


# Initialize database
def initialize_database(demo=False):
    if DATABASE_URL:
        from .cloud import initialize
        initialize(DATABASE_URL, demo)
        return
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS rejected_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            email TEXT,
            reason TEXT NOT NULL,
            rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("CREATE INDEX IF NOT EXISTS students_name_ci ON students (lower(name))")
    connection.commit()
    connection.close()


initialize_database()


# Student input model
class Student(BaseModel):
    student_id: int = Field(gt=0, le=9007199254740991)
    name: str = Field(min_length=1)
    email: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Name cannot be empty")

        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        value = value.strip().lower()

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email address")

        return value


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Data Redundancy Removal System is running!",
        "status": "success",
        "storage": "PostgreSQL" if DATABASE_URL else "SQLite"
    }


# Dashboard endpoint
@app.get("/dashboard")
def dashboard():
    if not HTML_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="Dashboard HTML file not found"
        )

    return FileResponse(HTML_PATH)


# Add student record
@app.post("/students", status_code=201)
def add_student(student: Student):
    connection = get_connection()

    marker = "%s" if DATABASE_URL else "?"
    try:
        if not DATABASE_URL:
            connection.execute("BEGIN IMMEDIATE")
        # The database decides the winner even when submissions arrive together.
        inserted = connection.execute(
            f"""INSERT INTO students (student_id, name, email)
                VALUES ({marker}, {marker}, {marker})
                ON CONFLICT DO NOTHING""",
            (student.student_id, student.name, student.email)
        ).rowcount
        if inserted == 0:
            id_exists = connection.execute(
                f"SELECT 1 FROM students WHERE student_id = {marker}",
                (student.student_id,)
            ).fetchone()
            reason = "Duplicate Student ID" if id_exists else "Duplicate Email"
            connection.execute(
                f"""INSERT INTO rejected_records (student_id, email, reason)
                    VALUES ({marker}, {marker}, {marker})""",
                (student.student_id, student.email, reason)
            )
            connection.commit()
            raise HTTPException(status_code=409, detail=reason)

        name_match = connection.execute(
            f"""SELECT 1 FROM students
                WHERE lower(name) = lower({marker}) AND student_id <> {marker}
                LIMIT 1""",
            (student.name, student.student_id)
        ).fetchone()
        connection.commit()
        if name_match:
            return {
                "message": "Accepted. False positive on name match. Both ID and email are unique.",
                "classification": "false_positive",
                "student_id": student.student_id
            }
        return {
            "message": "Record added successfully!",
            "classification": "unique",
            "student_id": student.student_id
        }
    finally:
        connection.close()


# View accepted records
@app.get("/students")
def get_students():
    connection = get_connection()

    try:
        records = connection.execute(
            "SELECT * FROM students ORDER BY student_id"
        ).fetchall()

        return {
            "total_records": len(records),
            "students": [dict(record) for record in records]
        }

    finally:
        connection.close()


# View rejected records
@app.get("/rejections")
def get_rejections():
    connection = get_connection()

    try:
        records = connection.execute(
            """
            SELECT * FROM rejected_records
            ORDER BY id DESC
            """
        ).fetchall()

        return {
            "total_rejections": len(records),
            "rejections": [dict(record) for record in records]
        }

    finally:
        connection.close()


# Dashboard statistics
@app.get("/statistics")
def get_statistics():
    connection = get_connection()

    try:
        counts = connection.execute("""
            SELECT (SELECT COUNT(*) FROM students) AS accepted,
                   (SELECT COUNT(*) FROM rejected_records) AS rejected
        """).fetchone()
        return {
            "accepted_records": counts["accepted"],
            "rejected_records": counts["rejected"],
            "total_submissions": counts["accepted"] + counts["rejected"]
        }
    finally:
        connection.close()
