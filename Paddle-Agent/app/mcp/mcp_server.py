import os
from fastmcp import FastMCP

try:
    from dotenv import load_dotenv, find_dotenv
    dotenv_path = find_dotenv(usecwd=True)
    load_dotenv(dotenv_path=dotenv_path, override=False)
except Exception:
    pass

from app.db.db_init import init_db
from app.db.db_core import get_conn
from app.mcp.mcp_tools import (
    get_availability_tool,
    create_reservation_tool,
    cancel_reservation_tool,
    list_user_reservations_tool,
)

MCP_HOST = os.getenv("MCP_HOST", "")
MCP_PORT = int(os.getenv("MCP_PORT", "0"))

mcp = FastMCP("PadelMCP")
mcp.tool(name="get_availability")(get_availability_tool)
mcp.tool(name="create_reservation")(create_reservation_tool)
mcp.tool(name="cancel_reservation")(cancel_reservation_tool)
mcp.tool(name="list_user_reservations")(list_user_reservations_tool)


if __name__ == "__main__":
    init_db()
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO courts(name, open_from, open_to) VALUES('Pista 1','08:00','23:00')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO courts(name, open_from, open_to) VALUES('Pista 2','08:00','23:00')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO courts(name, open_from, open_to) VALUES('Pista 3','08:00','23:00')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO courts(name, open_from, open_to) VALUES('Pista 4','08:00','23:00')"
        )

    print(
        f"[PadelMCP] Host={MCP_HOST} Port={MCP_PORT} (streamable-http, json_response=True)"
    )
    print(
        f"[PadelMCP] Endpoint único (JSON-RPC): http://{MCP_HOST}:{MCP_PORT}/mcp"
    )

    mcp.run(
        transport="streamable-http",
        host=MCP_HOST,
        port=MCP_PORT,
        json_response=True,
    )
