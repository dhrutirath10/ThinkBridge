
import sqlite3
from pathlib import Path

DB_NAME = Path(__file__).parent / "thinkbridge.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Coach', 'Learner')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS challenges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            objective TEXT NOT NULL,
            criteria TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            challenge_id INTEGER NOT NULL,
            learner_name TEXT NOT NULL,
            initial_answer TEXT NOT NULL,
            revised_answer TEXT,
            ai_feedback TEXT,
            initial_score REAL,
            revised_score REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (challenge_id) REFERENCES challenges(id)
        );
    """)

    conn.commit()
    conn.close()


def add_challenge(title, description, objective, criteria):
    conn = get_connection()

    conn.execute("""
        INSERT INTO challenges
        (title, description, objective, criteria)
        VALUES (?, ?, ?, ?)
    """, (title, description, objective, criteria))

    conn.commit()
    conn.close()


def get_challenges():
    conn = get_connection()

    rows = conn.execute("""
        SELECT * FROM challenges
        ORDER BY created_at DESC, id DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_submissions():
    conn = get_connection()

    rows = conn.execute("""
        SELECT submissions.*, challenges.title
        FROM submissions
        JOIN challenges
        ON submissions.challenge_id = challenges.id
        ORDER BY submissions.created_at DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def save_initial_submission(
    challenge_id,
    learner_name,
    initial_answer,
    ai_feedback,
    initial_score
):
    conn = get_connection()

    cursor = conn.execute("""
        INSERT INTO submissions (
            challenge_id,
            learner_name,
            initial_answer,
            ai_feedback,
            initial_score
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        challenge_id,
        learner_name,
        initial_answer,
        ai_feedback,
        initial_score
    ))

    submission_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return submission_id


def save_revised_submission(
    submission_id,
    revised_answer,
    revised_score
):
    conn = get_connection()

    conn.execute("""
        UPDATE submissions
        SET revised_answer = ?,
            revised_score = ?
        WHERE id = ?
    """, (
        revised_answer,
        revised_score,
        submission_id
    ))

    conn.commit()
    conn.close()
