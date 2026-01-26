import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "flappy.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"

def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

def upsert_player(conn, name: str) -> int:
    cur = conn.execute("SELECT id FROM players WHERE name = ? ORDER BY id DESC LIMIT 1", (name,))
    row = cur.fetchone()
    if row:
        return int(row["id"])
    cur = conn.execute("INSERT INTO players(name) VALUES(?)", (name,))
    return int(cur.lastrowid)

def insert_score(name: str, difficulty: str, score: int) -> int:
    with get_conn() as conn:
        player_id = upsert_player(conn, name)
        cur = conn.execute(
            "INSERT INTO scores(player_id, difficulty, score) VALUES(?,?,?)",
            (player_id, difficulty, score),
        )
        conn.commit()
        return int(cur.lastrowid)

def top_scores(difficulty: str, limit: int = 10):
    with get_conn() as conn:
        cur = conn.execute(
            """
            SELECT s.id, p.name, s.difficulty, s.score, s.created_at
            FROM scores s
            JOIN players p ON p.id = s.player_id
            WHERE s.difficulty = ?
            ORDER BY s.score DESC, s.created_at ASC
            LIMIT ?
            """,
            (difficulty, limit),
        )
        return [dict(r) for r in cur.fetchall()]
