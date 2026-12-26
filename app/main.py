
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from pathlib import Path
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


# Database connection
def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


# Initialize database
def initialize_database():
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

    connection.commit()
    connection.close()


initialize_database()


# Student input model
class Student(BaseModel):
    student_id: int = Field(gt=0)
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
        "status": "success"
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

    try:
        # Reserve the write transaction before checking either unique key.
        connection.execute("BEGIN IMMEDIATE")
        existing_id = connection.execute(
            "SELECT 1 FROM students WHERE student_id = ?",
            (student.student_id,)
        ).fetchone()

        existing_email = connection.execute(
            "SELECT 1 FROM students WHERE email = ? COLLATE NOCASE",
            (student.email,)
        ).fetchone()

        reason = None

        if existing_id:
            reason = "Duplicate Student ID"

        elif existing_email:
            reason = "Duplicate Email"

        if reason:
            connection.execute(
                """
                INSERT INTO rejected_records
                (student_id, email, reason)
                VALUES (?, ?, ?)
                """,
                (student.student_id, student.email, reason)
            )

            connection.commit()

            raise HTTPException(
                status_code=409,
                detail=reason
            )

        connection.execute(
            """
            INSERT INTO students
            (student_id, name, email)
            VALUES (?, ?, ?)
            """,
            (student.student_id, student.name, student.email)
        )

        connection.commit()

        return {
            "message": "Record added successfully!",
            "student_id": student.student_id
        }

    except sqlite3.IntegrityError:
        connection.rollback()

        raise HTTPException(
            status_code=409,
            detail="Duplicate record rejected!"
        )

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
        accepted = connection.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]

        rejected = connection.execute(
            "SELECT COUNT(*) FROM rejected_records"
        ).fetchone()[0]

        return {
            "accepted_records": accepted,
            "rejected_records": rejected,
            "total_submissions": accepted + rejected
        }

    finally:
        connection.close()
