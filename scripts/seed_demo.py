"""
Reusable seed script for DataGuard demo database.

Creates an isolated SQLite database at data/demo_records.db with:
- 100 unique accepted student records using fictional names and RFC 2606 example domains
- 30 rejected submission records (15 Duplicate Student ID, 15 Duplicate Email)
  spread across multiple dates for analytics visualization

Never touches data/records.db.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path
import random
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DEMO_DB = BASE_DIR / "data" / "demo_records.db"
ORIGINAL_DB = BASE_DIR / "data" / "records.db"

FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Ananya", "Arjun",
    "Bhavna", "Chirag", "Deepika", "Dev", "Diya",
    "Elena", "Ethan", "Farah", "Gaurav", "Hannah",
    "Ishaan", "Jaya", "Kabir", "Kavya", "Kenji",
    "Kiran", "Liam", "Maya", "Meera", "Mihir",
    "Nadia", "Nikhil", "Nisha", "Noah", "Omkar",
    "Pallavi", "Pranav", "Priya", "Rhea", "Rohan",
    "Roshni", "Samar", "Sana", "Sanjay", "Shreya",
    "Siddharth", "Sofia", "Tanvi", "Tarun", "Uma",
    "Varun", "Vedant", "Vidya", "Vikram", "Zoya",
]

LAST_NAMES = [
    "Acharya", "Agarwal", "Banerjee", "Bhatt", "Chauhan",
    "Das", "Desai", "Dutta", "Fernandes", "Ghosh",
    "Gupta", "Iyer", "Joshi", "Kapoor", "Khan",
    "Kulkarni", "Kumar", "Lin", "Malhotra", "Mehta",
    "Menon", "Mishra", "Nair", "Patel", "Pillai",
    "Rao", "Reddy", "Roy", "Saha", "Saxena",
    "Sen", "Sharma", "Shetty", "Singh", "Sinha",
    "Subramanian", "Takahashi", "Tiwari", "Verma", "Yadav",
]

EXAMPLE_DOMAINS = (
    ["example.com"] * 45
    + ["example.org"] * 35
    + ["example.net"] * 20
)


def build_students(rng: random.Random, count: int = 100) -> list[tuple[int, str, str]]:
    """Generate unique fictional student records."""
    all_pairs = [(f, l) for f in FIRST_NAMES for l in LAST_NAMES]
    rng.shuffle(all_pairs)
    chosen_pairs = all_pairs[:count]

    domains = list(EXAMPLE_DOMAINS)
    rng.shuffle(domains)

    students: list[tuple[int, str, str]] = []
    seen_emails: set[str] = set()

    for idx, (first, last) in enumerate(chosen_pairs):
        student_id = 1001 + idx
        name = f"{first} {last}"
        domain = domains[idx]
        base_local = f"{first.lower()}.{last.lower()}"
        email = f"{base_local}@{domain}"
        if email in seen_emails:
            email = f"{base_local}.{student_id}@{domain}"
        seen_emails.add(email)
        students.append((student_id, name, email))

    return students


def build_rejections(
    rng: random.Random,
    students: list[tuple[int, str, str]],
) -> list[tuple[int, str, str, str]]:
    """Generate 30 rejected records (15 Duplicate Student ID, 15 Duplicate Email) across 8 dates."""
    # Spread 30 rejections across 8 consecutive days ending 2026-12-02
    base_date = datetime(2026, 11, 25, 9, 0, 0)
    daily_counts = [2, 3, 4, 2, 5, 4, 6, 4]  # Sum = 30

    # Build 15 Duplicate Student ID + 15 Duplicate Email specs
    id_targets = rng.sample(students, 15)
    remaining_for_email = [s for s in students if s not in id_targets]
    email_targets = rng.sample(remaining_for_email, 15)

    specs: list[tuple[int, str, str]] = []
    for idx, (sid, _name, _email) in enumerate(id_targets, start=1):
        alt_domain = ["example.com", "example.org", "example.net"][idx % 3]
        specs.append((sid, f"duplicate.id.attempt{idx:02d}@{alt_domain}", "Duplicate Student ID"))

    for idx, (_sid, _name, email) in enumerate(email_targets, start=1):
        new_sid = 2000 + idx
        specs.append((new_sid, email, "Duplicate Email"))

    rng.shuffle(specs)

    rejections: list[tuple[int, str, str, str]] = []
    spec_idx = 0
    for day_offset, day_total in enumerate(daily_counts):
        day_start = base_date + timedelta(days=day_offset)
        # Generate ascending intra-day timestamps for realistic log order
        minute_offsets = sorted(rng.sample(range(0, 600), day_total))
        for m_offset in minute_offsets:
            sid, email, reason = specs[spec_idx]
            spec_idx += 1
            ts = (day_start + timedelta(minutes=m_offset, seconds=rng.randint(0, 59))).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            rejections.append((sid, email, reason, ts))

    return rejections


def seed_database(db_path: Path, seed: int = 42) -> dict[str, int]:
    """Create or reset the demo database and populate synthetic records."""
    resolved_target = db_path.resolve()
    if resolved_target == ORIGINAL_DB.resolve():
        raise ValueError(f"Refusing to modify original database: {ORIGINAL_DB}")

    resolved_target.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    students = build_students(rng, count=100)
    rejections = build_rejections(rng, students)

    connection = sqlite3.connect(resolved_target, timeout=10)
    try:
        connection.execute("DROP TABLE IF EXISTS students")
        connection.execute("DROP TABLE IF EXISTS rejected_records")

        connection.execute("""
            CREATE TABLE students (
                student_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE
            )
        """)

        connection.execute("""
            CREATE TABLE rejected_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER,
                email TEXT,
                reason TEXT NOT NULL,
                rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.executemany(
            "INSERT INTO students (student_id, name, email) VALUES (?, ?, ?)",
            students,
        )
        connection.executemany(
            "INSERT INTO rejected_records (student_id, email, reason, rejected_at) VALUES (?, ?, ?, ?)",
            rejections,
        )
        connection.commit()

        accepted_count = connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        rejected_count = connection.execute("SELECT COUNT(*) FROM rejected_records").fetchone()[0]
        dup_id_count = connection.execute(
            "SELECT COUNT(*) FROM rejected_records WHERE reason = 'Duplicate Student ID'"
        ).fetchone()[0]
        dup_email_count = connection.execute(
            "SELECT COUNT(*) FROM rejected_records WHERE reason = 'Duplicate Email'"
        ).fetchone()[0]

        return {
            "accepted": accepted_count,
            "rejected": rejected_count,
            "duplicate_id": dup_id_count,
            "duplicate_email": dup_email_count,
            "total": accepted_count + rejected_count,
        }
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic DataGuard demo SQLite database.")
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DEMO_DB,
        help=f"Target SQLite database path (default: {DEFAULT_DEMO_DB})",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible synthetic dataset (default: 42)",
    )
    args = parser.parse_args()

    summary = seed_database(args.db, seed=args.seed)
    print(f"Seeded demo database: {args.db.resolve()}")
    print(f"  Accepted students   : {summary['accepted']}")
    print(f"  Rejected records    : {summary['rejected']}")
    print(f"    - Duplicate ID    : {summary['duplicate_id']}")
    print(f"    - Duplicate Email : {summary['duplicate_email']}")
    print(f"  Total submissions   : {summary['total']}")


if __name__ == "__main__":
    main()
