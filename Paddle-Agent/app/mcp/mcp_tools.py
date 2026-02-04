
from typing import Dict
from app.db.db_core import create_reservation, cancel_reservation, list_availability, list_user_reservations

_VALID_DAYS = {"lunes", "martes", "miercoles", "jueves", "viernes", "sabado"}
_VALID_WEEK_SCOPE = {"esta", "siguiente"}

def _norm(s: str) -> str:
    return s.strip().lower()

def get_availability_tool(court_id: int, day_of_week: str, week_scope: str, step_minutes: int = 90) -> Dict:
    day, scope = _norm(day_of_week), _norm(week_scope)
    if day not in _VALID_DAYS or scope not in _VALID_WEEK_SCOPE:
        return {"slots": [], "error": "Día o semana inválidos"}
    slots = list_availability(court_id, day, scope, step_minutes)
    return {"slots": [{"start": s, "end": e} for s, e in slots]}

def create_reservation_tool(user_id: int, court_id: int, day_of_week: str, week_scope: str, start_time: str, end_time: str) -> Dict:
    day, scope = _norm(day_of_week), _norm(week_scope)
    if day not in _VALID_DAYS or scope not in _VALID_WEEK_SCOPE:
        return {"ok": False, "error": "Datos inválidos"}
    rid = create_reservation(user_id, court_id, day, scope, start_time, end_time)
    return {"ok": bool(rid), "reservation_id": rid}

def cancel_reservation_tool(reservation_id: int) -> Dict:
    return {"ok": cancel_reservation(reservation_id)}

def list_user_reservations_tool(user_id: int) -> Dict:
    return {"reservations": list_user_reservations(user_id)}
