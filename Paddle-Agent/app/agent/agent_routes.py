from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict
from app.agent.agent_core import run_agent_logic, MCP_URL
from fastmcp import Client

router = APIRouter(tags=["agent"])


class UserMessage(BaseModel):
    user_id: int
    text: str


@router.post("/chat")
async def chat(msg: UserMessage) -> Dict[str, str]:
    try:
        reply = await run_agent_logic(msg.user_id, msg.text)
        return {"reply": reply}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/_health")
async def health():
    try:
        async with Client(MCP_URL) as mcp:
            tools = await mcp.list_tools()
            return {"ok": True, "tools": [t.name for t in tools]}
    except Exception as e:
        return {"ok": False, "error": str(e)}
