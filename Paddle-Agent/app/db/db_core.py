import os
import sqlite3
import unicodedata
from contextlib import contextmanager
from typing import List, Dict, Tuple

try:
    from dotenv import load_dotenv, find_dotenv
    dotenv_path = find_dotenv(usecwd=True)
    load_dotenv(dotenv_path=dotenv_path, override=False)
except Exception:
    pass

DB_PATH = os.getenv("DB_PATH", "")


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.row_factory = sqlite3.Row
        yield conn
    finally:
        conn.commit()
        conn.close()


def ensure_user(telegram_id: str, default_name="Usuario") -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM users WHERE telegram_id=?", (telegram_id,)).fetchone()
        if row:
            return row["id"]
        conn.execute("INSERT INTO users(name, telegram_id) VALUES(?,?)", (default_name, telegram_id))
        return conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]


def to_minutes(hm: str) -> int:
    h, m = map(int, hm.split(":"))
    return h * 60 + m


def normalize_day(day: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", (day or "").strip().lower()) if unicodedata.category(c) != 'Mn')
    return {"lunes": "lunes", "martes": "martes", "miercoles": "miercoles", "jueves": "jueves", "viernes": "viernes", "sabado": "sabado", "domingo": "domingo"}.get(s, s)


def is_sunday_str(day: str) -> bool:
    return normalize_day(day) == "domingo"


def is_slot_free(court_id: int, day_of_week: str, week_scope: str, start: str, end: str) -> bool:
    with get_conn() as conn:
        rows = conn.execute("SELECT start_time,end_time FROM reservations WHERE court_id=? AND day_of_week=? AND week_scope=? AND status='active'", (court_id, normalize_day(day_of_week), week_scope)).fetchall()
    s, e = to_minutes(start), to_minutes(end)
    return all(not (s < to_minutes(r["end_time"]) and to_minutes(r["start_time"]) < e) for r in rows)


def create_reservation(user_id: int, court_id: int, day_of_week: str, week_scope: str, start: str, end: str):
    nd = normalize_day(day_of_week)
    if is_sunday_str(nd) or week_scope not in ("esta", "siguiente") or not is_slot_free(court_id, nd, week_scope, start, end):
        return None
    with get_conn() as conn:
        conn.execute("INSERT INTO reservations(user_id,court_id,day_of_week,week_scope,start_time,end_time) VALUES(?,?,?,?,?,?)", (user_id, court_id, nd, week_scope, start, end))
        return conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]


def cancel_reservation(res_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("UPDATE reservations SET status='cancelled' WHERE id=? AND status='active'", (res_id,))
        return cur.rowcount == 1


def list_availability(court_id: int, day_of_week: str, week_scope: str, step_minutes: int = 90) -> List[Tuple[str, str]]:
    nd = normalize_day(day_of_week)
    if is_sunday_str(nd):
        return []
    with get_conn() as conn:
        court = conn.execute("SELECT open_from,open_to FROM courts WHERE id=?", (court_id,)).fetchone()
    if not court:
        return []
    start, end = to_minutes(court["open_from"]), to_minutes(court["open_to"])
    with get_conn() as conn:
        busy = conn.execute("SELECT start_time,end_time FROM reservations WHERE court_id=? AND day_of_week=? AND week_scope=? AND status='active'", (court_id, nd, week_scope)).fetchall()
    def is_free(s, e): return all(not (s < to_minutes(r["end_time"]) and to_minutes(r["start_time"]) < e) for r in busy)
    slots, t = [], start
    while t + step_minutes <= end:
        if is_free(t, t + step_minutes):
            slots.append((f"{t//60:02d}:{t%60:02d}", f"{(t+step_minutes)//60:02d}:{(t+step_minutes)%60:02d}"))
        t += step_minutes
    return slots


def list_user_reservations(user_id: int) -> List[Dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT r.id,c.name AS court,r.day_of_week,r.week_scope,r.start_time,r.end_time FROM reservations r JOIN courts c ON r.court_id=c.id WHERE r.user_id=? AND r.status='active' ORDER BY r.day_of_week,r.start_time", (user_id,)).fetchall()
    return [dict(row) for row in rows]
