import os
import httpx

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
BASE = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

async def send_message(chat_id: int, text: str):
    async with httpx.AsyncClient(timeout=20) as client:
        await client.post(f"{BASE}/sendMessage", json={"chat_id": chat_id, "text": text})

def help_text() -> str:
    return (
        "Hola Soy tu asistente de reservas de Twins Padel Club.\n\n"
        "Ejemplos:\n"
        "- \"¿Qué huecos hay en la pista 1 el viernes de esta semana?\"\n"
        "- \"Quiero la pista 2 el martes de la siguiente semana de 16:00 a 17:30\"\n\n"
        "IMPORTANTE: Domingos cerrado y sólo hay 4 pistas disponibles actualmente.\n"
    )
