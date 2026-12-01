import sqlite3

DB_NAME = "leads.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT,
                contact TEXT,
                task TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def add_lead(user_id: int, name: str, contact: str, task: str):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            "INSERT INTO leads (user_id, name, contact, task) VALUES (?, ?, ?, ?)",
            (user_id, name, contact, task),
        )

def get_all_leads() -> list[tuple]:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            "SELECT id, user_id, name, contact, task, created_at FROM leads ORDER BY id DESC"
        )
        return cursor.fetchall()