import sqlite3
from contextlib import contextmanager

from app.config import database_path

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS groups (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)",
    "CREATE TABLE IF NOT EXISTS members (group_id INTEGER, name TEXT, position INTEGER)",
    """CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER,
        payer TEXT,
        amount TEXT,
        description TEXT
    )""",
    "CREATE TABLE IF NOT EXISTS expense_shares (expense_id INTEGER, name TEXT, position INTEGER)",
)


@contextmanager
def connect():
    conn = sqlite3.connect(database_path())
    conn.row_factory = sqlite3.Row
    try:
        for statement in SCHEMA:
            conn.execute(statement)
        yield conn
        conn.commit()
    finally:
        conn.close()


def _insert_names(conn, table, key_column, key, names):
    for index, person in enumerate(names):
        conn.execute(
            f"INSERT INTO {table} ({key_column}, name, position) VALUES (?, ?, ?)",
            (key, person, index),
        )


def insert_group(name, participants):
    with connect() as conn:
        cursor = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,))
        _insert_names(conn, "members", "group_id", cursor.lastrowid, participants)
        return cursor.lastrowid


def get_group(group_id):
    with connect() as conn:
        row = conn.execute("SELECT id, name FROM groups WHERE id = ?", (group_id,)).fetchone()
        if row is None:
            return None
        members = conn.execute(
            "SELECT name FROM members WHERE group_id = ? ORDER BY position", (group_id,)
        ).fetchall()
    return {"id": row["id"], "name": row["name"], "participants": [m["name"] for m in members]}


def insert_expense(group_id, payer, amount, description, participants):
    with connect() as conn:
        cursor = conn.execute(
            "INSERT INTO expenses (group_id, payer, amount, description) VALUES (?, ?, ?, ?)",
            (group_id, payer, amount, description),
        )
        _insert_names(conn, "expense_shares", "expense_id", cursor.lastrowid, participants)
        return cursor.lastrowid


def list_expenses(group_id):
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, payer, amount, description FROM expenses WHERE group_id = ? ORDER BY id",
            (group_id,),
        ).fetchall()
        return [_with_participants(conn, row) for row in rows]


def _with_participants(conn, row):
    shares = conn.execute(
        "SELECT name FROM expense_shares WHERE expense_id = ? ORDER BY position", (row["id"],)
    ).fetchall()
    return {
        "id": row["id"],
        "payer": row["payer"],
        "amount": row["amount"],
        "description": row["description"],
        "participants": [share["name"] for share in shares],
    }
