
import sqlite3
import secrets
from pathlib import Path
from datetime import datetime

# ==============================
# PATH CONFIGURATION
# ==============================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "interviews.db"


# ==============================
# DATABASE CONNECTION
# ==============================

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==============================
# DATABASE INITIALIZATION
# ==============================

def initialize_database():

    with get_connection() as conn:

        conn.executescript("""

        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT UNIQUE,
            job_title TEXT NOT NULL,
            company_name TEXT DEFAULT '',
            job_description TEXT NOT NULL,
            required_skills TEXT DEFAULT '',
            experience TEXT DEFAULT '',
            question_count INTEGER DEFAULT 5,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            email TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(job_id) REFERENCES jobs(id)
        );

        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT DEFAULT '',
            evaluation TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(candidate_id) REFERENCES candidates(id)
        );

        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL UNIQUE,
            report_text TEXT NOT NULL,
            score REAL DEFAULT 0,
            pdf_path TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(candidate_id) REFERENCES candidates(id)
        );

        """)

        # ==============================
        # COMPATIBILITY MIGRATIONS
        # ==============================

        ensure_column(conn, "jobs", "job_id", "TEXT")
        ensure_column(conn, "jobs", "company_name", "TEXT DEFAULT ''")
        ensure_column(conn, "jobs", "required_skills", "TEXT DEFAULT ''")
        ensure_column(conn, "jobs", "experience", "TEXT DEFAULT ''")
        ensure_column(conn, "jobs", "question_count", "INTEGER DEFAULT 5")
        ensure_column(conn, "jobs", "custom_question", "TEXT DEFAULT ''")
        ensure_column(conn, "jobs", "admin_id", "INTEGER")

        # Assign legacy jobs to the first registered admin, preserving existing data.
        first_admin = conn.execute("SELECT id FROM admins ORDER BY id LIMIT 1").fetchone()
        if first_admin:
            conn.execute("UPDATE jobs SET admin_id=? WHERE admin_id IS NULL", (first_admin["id"],))

        ensure_column(conn, "candidates", "created_at", "TEXT DEFAULT ''")

        ensure_column(conn, "interviews", "answer", "TEXT DEFAULT ''")
        ensure_column(conn, "interviews", "evaluation", "TEXT DEFAULT ''")
        ensure_column(conn, "interviews", "created_at", "TEXT DEFAULT ''")

        ensure_column(conn, "reports", "pdf_path", "TEXT DEFAULT ''")
        ensure_column(conn, "reports", "score", "REAL DEFAULT 0")
        ensure_column(conn, "reports", "created_at", "TEXT DEFAULT ''")

        # ==============================
        # GENERATE IDS FOR OLD JOBS
        # ==============================

        rows = conn.execute(
            "SELECT id, job_id FROM jobs"
        ).fetchall()

        used_ids = {
            row["job_id"]
            for row in rows
            if row["job_id"]
        }

        for row in rows:

            if not row["job_id"]:

                new_id = generate_job_id(used_ids)
                used_ids.add(new_id)

                conn.execute(
                    "UPDATE jobs SET job_id=? WHERE id=?",
                    (new_id, row["id"])
                )


# ==============================
# DATABASE MIGRATION HELPER
# ==============================

def ensure_column(conn, table, column, definition):

    columns = [
        row["name"]
        for row in conn.execute(f"PRAGMA table_info({table})")
    ]

    if column not in columns:

        conn.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )


# ==============================
# JOB ID GENERATOR
# ==============================

def generate_job_id(used_ids=None):

    if used_ids is None:
        used_ids = set()

    for _ in range(5000):

        job_code = str(secrets.randbelow(9000) + 1000)

        if job_code not in used_ids:
            return job_code

    raise RuntimeError("Unable to generate a unique Job ID.")


# ==============================
# ADMIN FUNCTIONS
# ==============================

def admin_count():

    with get_connection() as conn:

        result = conn.execute(
            "SELECT COUNT(*) FROM admins"
        ).fetchone()

        return result[0]


def create_admin(full_name, username, password_hash):

    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO admins
            (full_name, username, password_hash, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                full_name.strip(),
                username.strip(),
                password_hash,
                datetime.now().isoformat(timespec="seconds")
            )
        )


def get_admin_by_username(username):

    with get_connection() as conn:

        return conn.execute(
            "SELECT * FROM admins WHERE username=?",
            (username.strip(),)
        ).fetchone()


# ==============================
# JOB FUNCTIONS
# ==============================

def create_job(job_title, job_description, company_name="", required_skills="", experience="", question_count=5, custom_question="", admin_id=None):
    if admin_id is None: raise ValueError("Admin ownership is required to create a job.")
    with get_connection() as conn:
        existing=conn.execute("SELECT job_id FROM jobs").fetchall()
        used_ids={r["job_id"] for r in existing if r["job_id"]}
        job_code=generate_job_id(used_ids)
        conn.execute("INSERT INTO jobs (job_id,job_title,company_name,job_description,required_skills,experience,question_count,custom_question,created_at,admin_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
          (job_code,job_title.strip(),company_name.strip(),job_description.strip(),required_skills.strip(),experience.strip(),int(question_count),custom_question.strip(),datetime.now().isoformat(timespec="seconds"),admin_id))
        return job_code
def get_jobs(admin_id=None):
    with get_connection() as conn:
        if admin_id is None: return conn.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()
        return conn.execute("SELECT * FROM jobs WHERE admin_id=? ORDER BY id DESC",(admin_id,)).fetchall()
def get_job(job_id):

    with get_connection() as conn:

        return conn.execute(
            "SELECT * FROM jobs WHERE job_id=? OR id=?",
            (str(job_id), job_id)
        ).fetchone()


def get_job_by_pk(job_pk, admin_id=None):
    with get_connection() as conn:
        if admin_id is None: return conn.execute("SELECT * FROM jobs WHERE id=?",(job_pk,)).fetchone()
        return conn.execute("SELECT * FROM jobs WHERE id=? AND admin_id=?",(job_pk,admin_id)).fetchone()
def add_candidate(job_pk, name, email=""):

    with get_connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO candidates
            (job_id, name, email, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                job_pk,
                name.strip(),
                email.strip(),
                datetime.now().isoformat(timespec="seconds")
            )
        )

        return cursor.lastrowid


def get_candidates(job_pk=None, admin_id=None):
    with get_connection() as conn:
        if job_pk is not None:
            return conn.execute("SELECT * FROM candidates WHERE job_id=? ORDER BY id DESC",(job_pk,)).fetchall()
        if admin_id is None:
            return conn.execute("SELECT c.*,j.job_title,j.job_id AS public_job_id FROM candidates c JOIN jobs j ON j.id=c.job_id ORDER BY c.id DESC").fetchall()
        return conn.execute("SELECT c.*,j.job_title,j.job_id AS public_job_id FROM candidates c JOIN jobs j ON j.id=c.job_id WHERE j.admin_id=? ORDER BY c.id DESC",(admin_id,)).fetchall()
def save_interview_answer(
    candidate_id,
    question,
    answer,
    evaluation=""
):

    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO interviews
            (
                candidate_id,
                question,
                answer,
                evaluation,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                candidate_id,
                question,
                answer,
                evaluation if isinstance(evaluation, str)
                else str(evaluation),
                datetime.now().isoformat(timespec="seconds")
            )
        )


def get_candidate_answers(candidate_id):

    with get_connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM interviews
            WHERE candidate_id=?
            ORDER BY id
            """,
            (candidate_id,)
        ).fetchall()


# ==============================
# REPORT FUNCTIONS
# ==============================

def save_report(
    candidate_id,
    report_text,
    score,
    pdf_path=""
):
    with get_connection() as conn:

        # Check whether a report already exists for this candidate
        existing = conn.execute(
            """
            SELECT id
            FROM reports
            WHERE candidate_id = ?
            LIMIT 1
            """,
            (candidate_id,)
        ).fetchone()

        report_text = (
            report_text if isinstance(report_text, str)
            else str(report_text)
        )

        score = float(score or 0)
        pdf_path = str(pdf_path or "")
        created_at = datetime.now().isoformat(timespec="seconds")

        if existing:
            # Update existing report
            conn.execute(
                """
                UPDATE reports
                SET report_text = ?,
                    score = ?,
                    pdf_path = ?,
                    created_at = ?
                WHERE candidate_id = ?
                """,
                (
                    report_text,
                    score,
                    pdf_path,
                    created_at,
                    candidate_id
                )
            )
        else:
            # Insert new report
            conn.execute(
                """
                INSERT INTO reports
                (
                    candidate_id,
                    report_text,
                    score,
                    pdf_path,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    candidate_id,
                    report_text,
                    score,
                    pdf_path,
                    created_at
                )
            )


def get_report(candidate_id):

    with get_connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM reports
            WHERE candidate_id=?
            """,
            (candidate_id,)
        ).fetchone()


def get_candidate_reports(candidate_id=None, admin_id=None):
    with get_connection() as conn:
        if candidate_id is not None: return conn.execute("SELECT * FROM reports WHERE candidate_id=?",(candidate_id,)).fetchall()
        if admin_id is None: return conn.execute("SELECT r.*,c.name,c.email,j.job_title,j.job_id AS public_job_id FROM reports r JOIN candidates c ON c.id=r.candidate_id JOIN jobs j ON j.id=c.job_id ORDER BY r.id DESC").fetchall()
        return conn.execute("SELECT r.*,c.name,c.email,j.job_title,j.job_id AS public_job_id FROM reports r JOIN candidates c ON c.id=r.candidate_id JOIN jobs j ON j.id=c.job_id WHERE j.admin_id=? ORDER BY r.id DESC",(admin_id,)).fetchall()
def get_job_candidate_count(job_pk):

    with get_connection() as conn:

        result = conn.execute(
            """
            SELECT COUNT(*)
            FROM candidates
            WHERE job_id=?
            """,
            (job_pk,)
        ).fetchone()

        return result[0]


def get_dashboard_stats(admin_id=None):
    with get_connection() as conn:
        if admin_id is None:
            return (conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0],conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0])
        jobs=conn.execute("SELECT COUNT(*) FROM jobs WHERE admin_id=?",(admin_id,)).fetchone()[0]
        candidates=conn.execute("SELECT COUNT(*) FROM candidates c JOIN jobs j ON j.id=c.job_id WHERE j.admin_id=?",(admin_id,)).fetchone()[0]
        reports=conn.execute("SELECT COUNT(*) FROM reports r JOIN candidates c ON c.id=r.candidate_id JOIN jobs j ON j.id=c.job_id WHERE j.admin_id=?",(admin_id,)).fetchone()[0]
        return jobs,candidates,reports
def delete_candidate(candidate_id):
    """Delete a candidate and all related interview/report records."""
    pdf_paths = []
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT pdf_path FROM reports WHERE candidate_id=?",
            (candidate_id,)
        ).fetchall()
        pdf_paths = [r["pdf_path"] for r in rows if r["pdf_path"]]

        conn.execute("DELETE FROM reports WHERE candidate_id=?", (candidate_id,))
        conn.execute("DELETE FROM interviews WHERE candidate_id=?", (candidate_id,))
        conn.execute("DELETE FROM candidates WHERE id=?", (candidate_id,))

    for path in pdf_paths:
        try:
            p = Path(path)
            if p.exists():
                p.unlink()
        except OSError:
            pass


def delete_report(candidate_id):
    """Delete report database entry and its generated PDF, retaining candidate and answers."""
    pdf_path = ""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT pdf_path FROM reports WHERE candidate_id=?",
            (candidate_id,)
        ).fetchone()
        if row:
            pdf_path = row["pdf_path"] or ""
            conn.execute("DELETE FROM reports WHERE candidate_id=?", (candidate_id,))

    if pdf_path:
        try:
            p = Path(pdf_path)
            if p.exists():
                p.unlink()
        except OSError:
            pass


def delete_job(job_pk):
    """Delete a job and its candidates, interviews, reports and report PDFs."""
    pdf_paths = []
    with get_connection() as conn:
        candidate_rows = conn.execute(
            "SELECT id FROM candidates WHERE job_id=?", (job_pk,)
        ).fetchall()
        candidate_ids = [row["id"] for row in candidate_rows]
        for candidate_id in candidate_ids:
            rows = conn.execute(
                "SELECT pdf_path FROM reports WHERE candidate_id=?", (candidate_id,)
            ).fetchall()
            pdf_paths.extend(row["pdf_path"] for row in rows if row["pdf_path"])
            conn.execute("DELETE FROM reports WHERE candidate_id=?", (candidate_id,))
            conn.execute("DELETE FROM interviews WHERE candidate_id=?", (candidate_id,))
            conn.execute("DELETE FROM candidates WHERE id=?", (candidate_id,))
        conn.execute("DELETE FROM jobs WHERE id=?", (job_pk,))

    for path in pdf_paths:
        try:
            p = Path(path)
            if p.exists():
                p.unlink()
        except OSError:
            pass
