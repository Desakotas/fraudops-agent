from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from anyio import BrokenResourceError

from app.repository import DataGateway


def _extract_json_payload(text: str) -> Any | None:
    decoder = json.JSONDecoder()
    for index, character in enumerate(text):
        if character not in "[{":
            continue
        try:
            payload, _ = decoder.raw_decode(text[index:])
            return payload
        except json.JSONDecodeError:
            continue
    return None


class MongoMcpGateway(DataGateway):
    """Translate FraudOps domain tools to the official MongoDB MCP tools."""

    def __init__(
        self,
        database: str,
        connection_string: str | None = None,
        server_url: str | None = None,
        auth_token: str | None = None,
    ):
        if not connection_string and not server_url:
            raise ValueError(
                "MDB_MCP_CONNECTION_STRING or MDB_MCP_SERVER_URL is required"
            )
        self.database = database
        self.connection_string = connection_string
        self.server_url = server_url
        self.auth_token = auth_token

    @asynccontextmanager
    async def _session(self) -> AsyncIterator[Any]:
        from mcp import ClientSession, StdioServerParameters

        if self.server_url:
            from mcp.client.streamable_http import streamablehttp_client

            headers = (
                {"Authorization": f"Bearer {self.auth_token}"}
                if self.auth_token
                else None
            )
            async with streamablehttp_client(
                self.server_url, headers=headers
            ) as streams:
                read, write = streams[0], streams[1]
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session
            return

        from mcp.client.stdio import stdio_client

        env = os.environ.copy()
        env.update(
            {
                "MDB_MCP_CONNECTION_STRING": self.connection_string or "",
                "MDB_MCP_READ_ONLY": "false",
                "MDB_MCP_TELEMETRY": "disabled",
            }
        )
        params = StdioServerParameters(
            command="npx",
            args=["-y", "mongodb-mcp-server@latest"],
            env=env,
        )
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session
        except* BrokenResourceError:
            # mongodb-mcp-server 1.12 can close stdout after a completed
            # response while the Python MCP SDK is still draining the stream.
            pass

    async def _call(self, tool: str, arguments: dict[str, Any]) -> Any:
        async with self._session() as session:
            result = await session.call_tool(tool, arguments=arguments)
        if getattr(result, "isError", False):
            messages = [
                block.text
                for block in getattr(result, "content", [])
                if getattr(block, "text", None)
            ]
            raise RuntimeError("; ".join(messages) or f"MCP tool {tool} failed")
        structured = getattr(result, "structuredContent", None)
        if structured:
            return structured
        for block in getattr(result, "content", []):
            text = getattr(block, "text", None)
            if not text:
                continue
            payload = _extract_json_payload(text)
            if payload is not None:
                return payload
        return {}

    async def _find(
        self, collection: str, query: dict[str, Any], limit: int = 100
    ) -> list[dict[str, Any]]:
        payload = await self._call(
            "find",
            {
                "database": self.database,
                "collection": collection,
                "filter": query,
                "limit": limit,
            },
        )
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ("documents", "results", "data"):
                if isinstance(payload.get(key), list):
                    return payload[key]
        return []

    async def list_alerts(self) -> list[dict[str, Any]]:
        return await self._find("alerts", {}, limit=100)

    async def get_alert_by_id(self, alert_id: str) -> dict[str, Any] | None:
        items = await self._find("alerts", {"alert_id": alert_id}, limit=1)
        return items[0] if items else None

    async def get_customer_profile(
        self, customer_id: str
    ) -> dict[str, Any] | None:
        items = await self._find(
            "customers", {"customer_id": customer_id}, limit=1
        )
        return items[0] if items else None

    async def get_account_profile(
        self, account_id: str
    ) -> dict[str, Any] | None:
        items = await self._find("accounts", {"account_id": account_id}, limit=1)
        return items[0] if items else None

    async def get_transactions_by_alert(
        self, alert_id: str
    ) -> list[dict[str, Any]]:
        return await self._find("transactions", {"alert_ids": alert_id}, limit=500)

    async def get_related_accounts(
        self, account_id: str
    ) -> list[dict[str, Any]]:
        transactions = await self._find(
            "transactions",
            {
                "$or": [
                    {"from_account_id": account_id},
                    {"to_account_id": account_id},
                ]
            },
            limit=500,
        )
        related_ids = {
            tx["to_account_id"]
            if tx["from_account_id"] == account_id
            else tx["from_account_id"]
            for tx in transactions
        }
        if not related_ids:
            return []
        return await self._find(
            "accounts", {"account_id": {"$in": sorted(related_ids)}}, limit=100
        )

    async def get_previous_cases(
        self, customer_id: str
    ) -> list[dict[str, Any]]:
        return await self._find("cases", {"customer_id": customer_id}, limit=25)

    async def get_case(self, case_id: str) -> dict[str, Any] | None:
        items = await self._find("cases", {"case_id": case_id}, limit=1)
        return items[0] if items else None

    async def insert_investigation_memo(
        self, case_id: str, memo: dict[str, Any]
    ) -> None:
        await self._call(
            "update-many",
            {
                "database": self.database,
                "collection": "cases",
                "filter": {"case_id": case_id},
                "update": {"$push": {"investigation_memos": memo}},
            },
        )

    async def create_follow_up_tasks(
        self, case_id: str, tasks: list[dict[str, Any]]
    ) -> None:
        await self._call(
            "update-many",
            {
                "database": self.database,
                "collection": "cases",
                "filter": {"case_id": case_id},
                "update": {"$set": {"follow_up_tasks": tasks}},
            },
        )

    async def update_case_status(self, case_id: str, status: str) -> None:
        await self._call(
            "update-many",
            {
                "database": self.database,
                "collection": "cases",
                "filter": {"case_id": case_id},
                "update": {"$set": {"status": status}},
            },
        )
        await self._call(
            "update-many",
            {
                "database": self.database,
                "collection": "alerts",
                "filter": {"case_id": case_id},
                "update": {"$set": {"status": status}},
            },
        )
