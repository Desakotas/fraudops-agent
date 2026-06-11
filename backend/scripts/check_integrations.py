from __future__ import annotations

import asyncio
import sys

from app.config import Settings
from app.mcp_gateway import MongoMcpGateway


async def check_gemini(settings: Settings) -> bool:
    if settings.genai_backend == "vertex" and not settings.google_cloud_project:
        print("[Gemini/Vertex] SKIP: GOOGLE_CLOUD_PROJECT is not configured")
        return False
    if settings.genai_backend == "developer" and not settings.google_api_key:
        print("[Gemini/Developer API] SKIP: GOOGLE_API_KEY is not configured")
        return False

    from google import genai

    try:
        if settings.genai_backend == "vertex":
            client = genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location,
            )
        else:
            client = genai.Client(api_key=settings.google_api_key)
        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents="Reply with exactly: FRAUDOPS_OK",
        )
        ok = "FRAUDOPS_OK" in (response.text or "")
        print(
            f"[Gemini/{settings.genai_backend}] "
            f"{'OK' if ok else 'FAIL'}: model={settings.gemini_model}"
        )
        return ok
    except Exception as exc:
        print(
            f"[Gemini/{settings.genai_backend}] FAIL: "
            f"{type(exc).__name__}: {exc}"
        )
        return False


async def check_mcp(settings: Settings) -> bool:
    if not settings.mcp_connection_string and not settings.mcp_server_url:
        print(
            "[MongoDB MCP] SKIP: configure MDB_MCP_CONNECTION_STRING "
            "or MDB_MCP_SERVER_URL"
        )
        return False

    try:
        gateway = MongoMcpGateway(
            database=settings.mongodb_database,
            connection_string=settings.mcp_connection_string,
            server_url=settings.mcp_server_url,
            auth_token=settings.mcp_auth_token,
        )
        alert = await gateway.get_alert_by_id("A-1027")
        if not alert:
            print(
                "[MongoDB MCP] FAIL: connection succeeded, but A-1027 "
                "was not found. Load the seed data first."
            )
            return False
        print(
            "[MongoDB MCP] OK: "
            f"database={settings.mongodb_database}, alert=A-1027"
        )
        return True
    except Exception as exc:
        print(f"[MongoDB MCP] FAIL: {type(exc).__name__}: {exc}")
        return False


async def main() -> int:
    settings = Settings.from_env()
    print("FraudOps integration check")
    print(f"DATA_MODE={settings.data_mode}")
    gemini_ok, mcp_ok = await asyncio.gather(
        check_gemini(settings),
        check_mcp(settings),
    )
    return 0 if gemini_ok and mcp_ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
