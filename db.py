import os
import sqlite3
from typing import List, Dict, Optional, Tuple

DB_FILE = os.path.join(os.path.dirname(__file__), "apptracker.db")

JOB_BOARDS = ("LinkedIn", "Indeed", "Company Site")
STATUSES = ("Waiting", "Rejected", "Ghosted", "Interview", "Accepted")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            job_id TEXT,
            applied_date TEXT NOT NULL DEFAULT (date('now')),
            salary INTEGER,
            job_board TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE,
            CHECK(job_board IN ('LinkedIn','Indeed','Company Site')),
            CHECK(status IN ('Waiting','Rejected','Ghosted','Interview','Accepted'))
        );
        """
    )

    cur.execute("CREATE INDEX IF NOT EXISTS idx_app_company ON applications(company_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_app_applied ON applications(applied_date);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_app_status ON applications(status);")

    conn.commit()
    conn.close()


# Company DAO

def get_or_create_company(name: str) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM companies WHERE name = ?", (name.strip(),))
    row = cur.fetchone()
    if row:
        company_id = row["id"]
    else:
        cur.execute("INSERT INTO companies(name) VALUES(?)", (name.strip(),))
        company_id = cur.lastrowid
        conn.commit()
    conn.close()
    return company_id


def list_companies() -> List[Dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM companies ORDER BY name ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# Applications DAO

def add_application(
    company_name: str,
    title: str,
    job_id: Optional[str],
    applied_date: Optional[str],
    salary: Optional[int],
    job_board: str,
    status: str,
) -> int:
    if job_board not in JOB_BOARDS:
        raise ValueError(f"Invalid job board: {job_board}")
    if status not in STATUSES:
        raise ValueError(f"Invalid status: {status}")

    company_id = get_or_create_company(company_name)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO applications(company_id, title, job_id, applied_date, salary, job_board, status)
        VALUES(?, ?, ?, COALESCE(?, date('now')), ?, ?, ?)
        """,
        (company_id, title.strip(), job_id, applied_date, salary, job_board, status),
    )
    app_id = cur.lastrowid
    conn.commit()
    conn.close()
    return app_id


def update_status(app_id: int, status: str) -> None:
    if status not in STATUSES:
        raise ValueError(f"Invalid status: {status}")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
    conn.commit()
    conn.close()


def list_applications(order_by: Optional[str] = None, ascending: bool = True) -> List[Dict]:
    # Order_by can be: company, title, applied_date
    valid = {None, "company", "title", "applied_date"}
    if order_by not in valid:
        order_by = None
    order_clause = ""
    if order_by == "company":
        order_clause = f"ORDER BY c.name {'ASC' if ascending else 'DESC'}"
    elif order_by == "title":
        order_clause = f"ORDER BY a.title {'ASC' if ascending else 'DESC'}"
    elif order_by == "applied_date":
        order_clause = f"ORDER BY a.applied_date {'ASC' if ascending else 'DESC'}"

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT a.id, c.name AS company, a.title, a.job_id, a.applied_date, a.salary, a.job_board, a.status
        FROM applications a
        JOIN companies c ON a.company_id = c.id
        {order_clause}
        """
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def apply_ghosted_on_startup() -> int:
    """
    Update applications to Ghosted when status is Waiting and applied_date is 30+ days ago.
    Returns number of rows updated.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE applications
        SET status = 'Ghosted'
        WHERE status = 'Waiting'
          AND julianday('now') - julianday(applied_date) >= 30
        """
    )
    count = conn.total_changes
    conn.commit()
    conn.close()
    return count


# Analytics

def count_last_30_days() -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) AS cnt FROM applications WHERE julianday('now') - julianday(applied_date) <= 30"
    )
    row = cur.fetchone()
    conn.close()
    return int(row["cnt"]) if row else 0


def breakdown_by_status() -> List[Tuple[str, int]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT status, COUNT(*) AS cnt FROM applications GROUP BY status ORDER BY cnt DESC"
    )
    rows = cur.fetchall()
    conn.close()
    return [(r["status"], r["cnt"]) for r in rows]


def breakdown_by_company() -> List[Tuple[str, int]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.name AS company, COUNT(*) AS cnt
        FROM applications a
        JOIN companies c ON a.company_id = c.id
        GROUP BY c.name
        ORDER BY cnt DESC
        """
    )
    rows = cur.fetchall()
    conn.close()
    return [(r["company"], r["cnt"]) for r in rows]
