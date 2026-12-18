
import sqlite3
import secrets
from pathlib import Path

DB_NAME = Path(__file__).parent / "thinkbridge.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def add_column(conn, table, column, definition):
    columns = [
        row["name"]
        for row in conn.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()
    ]

    if column not in columns:
        conn.execute(
            f"ALTER TABLE {table} "
            f"ADD COLUMN {column} {definition}"
        )


def init_db():
    conn = get_connection()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
                CHECK(role IN ('Coach', 'Learner')),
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
            FOREIGN KEY (challenge_id)
                REFERENCES challenges(id)
        );

        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            learner_id INTEGER NOT NULL,
            challenge_id INTEGER NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(learner_id, challenge_id),
            FOREIGN KEY (learner_id) REFERENCES users(id),
            FOREIGN KEY (challenge_id)
                REFERENCES challenges(id)
        );
    """)

    add_column(
        conn, "challenges", "coach_id", "INTEGER"
    )

    add_column(
        conn, "challenges", "invite_code", "TEXT"
    )

    add_column(
        conn, "submissions", "learner_id", "INTEGER"
    )

    add_column(
        conn, "submissions", "revised_feedback", "TEXT"
    )

    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        unique_invite_code ON challenges(invite_code)
    """)

    conn.commit()
    conn.close()


def add_challenge(
    title, description, objective, criteria, coach_id
):
    conn = get_connection()

    invite_code = "TB-" + secrets.token_hex(6).upper()

    conn.execute("""
        INSERT INTO challenges (
            title, description, objective,
            criteria, coach_id, invite_code
        )
        SELECT ?, ?, ?, ?, id, ?
        FROM users
        WHERE id = ? AND role = 'Coach'
    """, (
        title, description, objective,
        criteria, invite_code, coach_id
    ))

    conn.commit()
    conn.close()

    return invite_code


def get_challenges(coach_id):
    conn = get_connection()

    rows = conn.execute("""
        SELECT * FROM challenges
        WHERE coach_id = ?
        ORDER BY id DESC
    """, (coach_id,)).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def join_challenge(learner_id, invite_code):
    conn = get_connection()

    challenge = conn.execute("""
        SELECT id FROM challenges
        WHERE invite_code = ?
    """, (invite_code.strip().upper(),)).fetchone()

    if not challenge:
        conn.close()
        return False, "Invalid invitation code."

    cursor = conn.execute("""
        INSERT OR IGNORE INTO enrollments
        (learner_id, challenge_id)
        SELECT id, ? FROM users
        WHERE id = ? AND role = 'Learner'
    """, (challenge["id"], learner_id))

    conn.commit()
    conn.close()

    if cursor.rowcount == 0:
        return False, "Already joined or access denied."

    return True, "Challenge joined successfully!"


def get_learner_challenges(learner_id):
    conn = get_connection()

    rows = conn.execute("""
        SELECT challenges.*
        FROM challenges
        JOIN enrollments
        ON challenges.id = enrollments.challenge_id
        WHERE enrollments.learner_id = ?
        ORDER BY challenges.id DESC
    """, (learner_id,)).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_submissions(coach_id):
    conn = get_connection()

    rows = conn.execute("""
        SELECT submissions.*, challenges.title
        FROM submissions
        JOIN challenges
        ON submissions.challenge_id = challenges.id
        WHERE challenges.coach_id = ?
        ORDER BY submissions.id DESC
    """, (coach_id,)).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def save_initial_submission(
    challenge_id,
    learner_name,
    initial_answer,
    ai_feedback,
    initial_score,
    learner_id
):
    conn = get_connection()

    cursor = conn.execute("""
        INSERT INTO submissions (
            challenge_id,
            learner_name,
            initial_answer,
            ai_feedback,
            initial_score,
            learner_id
        )
        SELECT ?, ?, ?, ?, ?, learner_id
        FROM enrollments
        WHERE learner_id = ?
        AND challenge_id = ?
    """, (
        challenge_id,
        learner_name,
        initial_answer,
        ai_feedback,
        initial_score,
        learner_id,
        challenge_id
    ))

    if cursor.rowcount != 1:
        conn.close()
        raise PermissionError("Challenge access denied.")

    submission_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return submission_id


def save_revised_submission(
    submission_id,
    revised_answer,
    revised_score,
    learner_id,
    revised_feedback
):
    conn = get_connection()

    cursor = conn.execute("""
        UPDATE submissions
        SET revised_answer = ?,
            revised_score = ?,
            revised_feedback = ?
        WHERE id = ?
        AND learner_id = ?
        AND revised_answer IS NULL
    """, (
        revised_answer,
        revised_score,
        revised_feedback,
        submission_id,
        learner_id
    ))

    if cursor.rowcount != 1:
        conn.close()
        raise PermissionError(
            "Submission unavailable or already completed."
        )

    conn.commit()
    conn.close()


def get_latest_submission(learner_id, challenge_id):
    conn = get_connection()

    row = conn.execute("""
        SELECT * FROM submissions
        WHERE learner_id = ?
        AND challenge_id = ?
        ORDER BY id DESC
        LIMIT 1
    """, (learner_id, challenge_id)).fetchone()

    conn.close()

    return dict(row) if row else None
