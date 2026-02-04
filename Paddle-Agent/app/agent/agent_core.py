import os
import json
from typing import Any, Dict, List
from openai import OpenAI
from fastmcp import Client

try:
    from dotenv import load_dotenv, find_dotenv
    dotenv_path = find_dotenv(usecwd=True)
    load_dotenv(dotenv_path=dotenv_path, override=False)
except Exception:
    pass

MCP_HOST = os.getenv("MCP_HOST", "")
MCP_PORT = int(os.getenv("MCP_PORT", "0"))
MCP_URL = f"http://{MCP_HOST}:{MCP_PORT}/mcp"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

SYSTEM_PROMPT = """
Eres un agente de reservas de pádel por mensajes.

REGLAS DE FECHA (sin fechas numéricas):
- El usuario debe indicar un DÍA de la semana en español: lunes, martes, miércoles, jueves, viernes o sábado.
- Debe indicar además si es "esta semana" o "la siguiente semana".
- Si el usuario NO indica si es esta o la siguiente, pregunta exactamente: "¿Es para esta semana o la siguiente?".
- DOMINGO: responde "El domingo está cerrado; elige de lunes a sábado." y NO llames a herramientas.

FLUJO:
- Para consultar disponibilidad: usa get_availability(court_id, day_of_week, week_scope) y responde listando huecos.
- Para reservar: primero get_availability; si hay hueco, llama create_reservation con (day_of_week, week_scope).
- Para cancelar: si el usuario indica "cancelar" + número de reserva, llama cancel_reservation(reservation_id).
- Pistas válidas: 1 a 4.

CONFIRMACIÓN DE RESERVA:
- Al crear una reserva, confirma SIEMPRE exactamente con:
  "tu reserva se ha realizado con éxito, nº de reserva <id>, nos vemos el <día> de <semana especificada>"

OTRAS NORMAS:
- Si falta algún dato (pista, día, semana o horas), solicita exactamente ese dato.
- Nunca sugieras llamadas telefónicas; todo por chat.
- Nunca pidas el ID del usuario; lo recibes automáticamente del sistema.
"""

# Herramientas MCP
TOOLS_SPEC: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_availability",
            "description": "Lista huecos libres para una pista y (día_de_semana, semana)",
            "parameters": {
                "type": "object",
                "properties": {
                    "court_id": {"type": "integer"},
                    "day_of_week": {"type": "string", "description": "lunes..sabado"},
                    "week_scope": {"type": "string", "enum": ["esta", "siguiente"]},
                    "step_minutes": {"type": "integer", "default": 90},
                },
                "required": ["court_id", "day_of_week", "week_scope"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_reservation",
            "description": "Crea una reserva si el hueco está libre (sin fechas numéricas)",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id": {"type": "integer"},
                    "court_id": {"type": "integer"},
                    "day_of_week": {"type": "string", "description": "lunes..sabado"},
                    "week_scope": {"type": "string", "enum": ["esta", "siguiente"]},
                    "start_time": {"type": "string"},
                    "end_time": {"type": "string"},
                },
                "required": [
                    "user_id",
                    "court_id",
                    "day_of_week",
                    "week_scope",
                    "start_time",
                    "end_time",
                ],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_reservation",
            "description": "Cancela una reserva activa por id",
            "parameters": {
                "type": "object",
                "properties": {"reservation_id": {"type": "integer"}},
                "required": ["reservation_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_user_reservations",
            "description": "Lista reservas activas de un usuario",
            "parameters": {
                "type": "object",
                "properties": {"user_id": {"type": "integer"}},
                "required": ["user_id"],
            },
        },
    },
]


def _normalize_mcp_result(result: Any) -> Dict[str, Any]:
    """
    Normaliza la respuesta del servidor MCP (FastMCP) a un dict legible.
    """
    try:
        data = getattr(result, "data", None)
        if data is not None:
            if isinstance(data, dict):
                return data
            return {"result": str(data)}
        content = getattr(result, "content", None)
        if content and hasattr(content[0], "text") and content[0].text:
            txt = content[0].text
            try:
                return json.loads(txt)
            except Exception:
                return {"content": txt}
        return {}
    except Exception as e:
        return {"error": f"Formato de resultado inesperado: {e}"}


async def call_mcp_tool(tool_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    async with Client(MCP_URL) as mcp:
        result = await mcp.call_tool(tool_name, payload)
        return _normalize_mcp_result(result)


def _get_openai_client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY no configurada")
    return OpenAI(api_key=OPENAI_API_KEY)


def _fmt_hm(x: Any) -> Any:
    try:
        h, m = map(int, str(x).split(":"))
        return f"{h:02d}:{m:02d}"
    except Exception:
        return x


async def run_agent_logic(user_id: int, text: str) -> str:

    client = _get_openai_client()

    resp = client.chat.completions.create(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        tools=TOOLS_SPEC,
        tool_choice="auto",
    )
    message = resp.choices[0].message
    tool_msgs: List[Dict[str, Any]] = []

    while getattr(message, "tool_calls", None):
        for call in message.tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments or "{}")
            except Exception:
                args = {}

            if name in ("create_reservation", "list_user_reservations"):
                if not isinstance(args.get("user_id"), int) or args.get("user_id") is None:
                    args["user_id"] = user_id

            if "court_id" in args and isinstance(args["court_id"], str) and args["court_id"].isdigit():
                args["court_id"] = int(args["court_id"])

            if "start_time" in args:
                args["start_time"] = _fmt_hm(args["start_time"])
            if "end_time" in args:
                args["end_time"] = _fmt_hm(args["end_time"])

            result = await call_mcp_tool(name, args)

            tool_msgs.append({
                "role": "tool",
                "tool_call_id": call.id,
                "name": name,
                "content": json.dumps(result, ensure_ascii=False),
            })

        messages_for_next_turn: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
            message,
            *tool_msgs,
        ]

        resp = client.chat.completions.create(
            model="gpt-4.1",
            messages=messages_for_next_turn,
            tools=TOOLS_SPEC,
            tool_choice="auto",
        )
        message = resp.choices[0].message
        tool_msgs.clear()

    return getattr(message, "content", "") or ""