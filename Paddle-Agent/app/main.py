from fastapi import FastAPI
from app.agent.agent_routes import router as agent_router
from app.telegram.telegram_routes import router as telegram_router

app = FastAPI(title="Padel Agent (MCP)")
app.include_router(agent_router)
app.include_router(telegram_router)
