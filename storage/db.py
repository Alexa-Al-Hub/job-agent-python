import sqlite3
from datetime import datetime
from config import DB_PATH


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            title TEXT NOT NULL,
            company TEXT,
            url TEXT UNIQUE NOT NULL,
            description TEXT,
            salary TEXT,
            status TEXT DEFAULT 'found',
            cv_path TEXT,
            applied_at TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def job_exists(url: str) -> bool:
    conn = get_connection()
    row = conn.execute("SELECT 1 FROM jobs WHERE url = ?", (url,)).fetchone()
    conn.close()
    return row is not None


def insert_job(platform: str, title: str, company: str, url: str,
               description: str = "", salary: str = "") -> int | None:
    if job_exists(url):
        return None
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO jobs (platform, title, company, url, description, salary) VALUES (?, ?, ?, ?, ?, ?)",
        (platform, title, company, url, description, salary)
    )
    conn.commit()
    job_id = cur.lastrowid
    conn.close()
    return job_id


def update_status(job_id: int, status: str, cv_path: str = None):
    conn = get_connection()
    if status == "applied":
        conn.execute(
            "UPDATE jobs SET status = ?, cv_path = ?, applied_at = ? WHERE id = ?",
            (status, cv_path, datetime.now().isoformat(), job_id)
        )
    else:
        conn.execute("UPDATE jobs SET status = ?, cv_path = ? WHERE id = ?",
                     (status, cv_path, job_id))
    conn.commit()
    conn.close()


def get_jobs_by_status(status: str) -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM jobs WHERE status = ?", (status,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_today_application_count() -> int:
    conn = get_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM jobs WHERE applied_at LIKE ?",
        (f"{today}%",)
    ).fetchone()
    conn.close()
    return row["cnt"] if row else 0
