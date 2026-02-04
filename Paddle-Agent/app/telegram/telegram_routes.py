import os
import httpx
from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException
from app.db.db_core import ensure_user
from app.agent.agent_core import run_agent_logic
from app.telegram.telegram_utils import help_text, send_message

try:
    from dotenv import load_dotenv, find_dotenv
    dotenv_path = find_dotenv(usecwd=True)
    load_dotenv(dotenv_path=dotenv_path, override=False)
except Exception:
    pass

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
BASE = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

router = APIRouter(prefix="/telegram", tags=["telegram"])


@router.post("/webhook")
async def telegram_webhook(update: Dict[str, Any]):
    message = update.get("message") or update.get("edited_message") or {}
    chat_id = message.get("chat", {}).get("id")
    text: Optional[str] = message.get("text")
    if not chat_id or text is None:
        return {"ok": True}
    if text.strip() in ("/start", "/help"):
        await send_message(chat_id, help_text())
        return {"ok": True}
    user_id = ensure_user(str(chat_id))
    try:
        reply = await run_agent_logic(user_id, text)
    except Exception as e:
        reply = f"Error en el agente: {e}"
    await send_message(chat_id, reply)
    return {"ok": True}


@router.post("/set_webhook")
async def set_webhook(url: Dict[str, str]):
    target = url.get("url")
    if not target:
        raise HTTPException(status_code=400, detail="Falta 'url'")
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(f"{BASE}/setWebhook", params={"url": target})
        return r.json()


@router.post("/delete_webhook")
async def delete_webhook():
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(f"{BASE}/deleteWebhook")
        return r.json()
