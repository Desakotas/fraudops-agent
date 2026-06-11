from __future__ import annotations

import os

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
    StreamableHTTPConnectionParams,
)
from mcp import StdioServerParameters


def _mcp_toolset() -> McpToolset:
    server_url = os.getenv("MDB_MCP_SERVER_URL")
    if server_url:
        headers = {}
        if token := os.getenv("MCP_AUTH_TOKEN"):
            headers["Authorization"] = f"Bearer {token}"
        connection = StreamableHTTPConnectionParams(
            url=server_url,
            headers=headers,
        )
    else:
        env = {
            "MDB_MCP_CONNECTION_STRING": os.getenv(
                "MDB_MCP_CONNECTION_STRING", ""
            ),
            "MDB_MCP_READ_ONLY": "false",
            "MDB_MCP_TELEMETRY": "disabled",
        }
        connection = StdioConnectionParams(
            server_params=StdioServerParameters(
                command="npx",
                args=["-y", "mongodb-mcp-server@latest"],
                env=env,
            )
        )
    return McpToolset(
        connection_params=connection,
        tool_filter=["find", "update-one"],
    )


root_agent = LlmAgent(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
    name="fraudops_agent",
    description="Investigates synthetic financial alerts for human analysts.",
    instruction="""
Review synthetic financial alerts using MongoDB MCP evidence. Retrieve the
alert, customer, account, transactions, related accounts, and prior cases
before drafting a memo. Never calculate graph metrics yourself; use metrics
provided by the FraudOps API. Never make a final fraud determination or
recommend a SAR. All insert-many and update-one actions require explicit human
approval in the FraudOps application before they may be called.
""".strip(),
    tools=[_mcp_toolset()],
)
