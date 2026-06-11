from __future__ import annotations

import asyncio
import copy
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class DataGateway(ABC):
    @abstractmethod
    async def list_alerts(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_alert_by_id(self, alert_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_customer_profile(
        self, customer_id: str
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_account_profile(
        self, account_id: str
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_transactions_by_alert(
        self, alert_id: str
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_related_accounts(
        self, account_id: str
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_previous_cases(
        self, customer_id: str
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_case(self, case_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def insert_investigation_memo(
        self, case_id: str, memo: dict[str, Any]
    ) -> None: ...

    @abstractmethod
    async def create_follow_up_tasks(
        self, case_id: str, tasks: list[dict[str, Any]]
    ) -> None: ...

    @abstractmethod
    async def update_case_status(self, case_id: str, status: str) -> None: ...

    async def reset(self) -> None:
        raise NotImplementedError("Reset is only available for synthetic data")


class SyntheticDataGateway(DataGateway):
    def __init__(self, seed_path: Path):
        self.seed_path = seed_path
        self._lock = asyncio.Lock()
        self._seed = self._load()
        self._data = copy.deepcopy(self._seed)

    def _load(self) -> dict[str, Any]:
        with self.seed_path.open(encoding="utf-8") as handle:
            return json.load(handle)

    @staticmethod
    def _copy(value: Any) -> Any:
        return copy.deepcopy(value)

    async def list_alerts(self) -> list[dict[str, Any]]:
        alerts = sorted(
            self._data["alerts"], key=lambda item: item["created_at"], reverse=True
        )
        return self._copy(alerts)

    async def get_alert_by_id(self, alert_id: str) -> dict[str, Any] | None:
        item = next(
            (alert for alert in self._data["alerts"] if alert["alert_id"] == alert_id),
            None,
        )
        return self._copy(item)

    async def get_customer_profile(
        self, customer_id: str
    ) -> dict[str, Any] | None:
        item = next(
            (
                customer
                for customer in self._data["customers"]
                if customer["customer_id"] == customer_id
            ),
            None,
        )
        return self._copy(item)

    async def get_account_profile(
        self, account_id: str
    ) -> dict[str, Any] | None:
        item = next(
            (
                account
                for account in self._data["accounts"]
                if account["account_id"] == account_id
            ),
            None,
        )
        return self._copy(item)

    async def get_transactions_by_alert(
        self, alert_id: str
    ) -> list[dict[str, Any]]:
        items = [
            transaction
            for transaction in self._data["transactions"]
            if alert_id in transaction.get("alert_ids", [])
        ]
        return self._copy(sorted(items, key=lambda item: item["timestamp"]))

    async def get_related_accounts(
        self, account_id: str
    ) -> list[dict[str, Any]]:
        related_ids: set[str] = set()
        for transaction in self._data["transactions"]:
            if transaction["from_account_id"] == account_id:
                related_ids.add(transaction["to_account_id"])
            if transaction["to_account_id"] == account_id:
                related_ids.add(transaction["from_account_id"])
        items = [
            account
            for account in self._data["accounts"]
            if account["account_id"] in related_ids
        ]
        return self._copy(items[:25])

    async def get_previous_cases(
        self, customer_id: str
    ) -> list[dict[str, Any]]:
        items = [
            case
            for case in self._data["cases"]
            if case["customer_id"] == customer_id
        ]
        return self._copy(items)

    async def get_case(self, case_id: str) -> dict[str, Any] | None:
        item = next(
            (case for case in self._data["cases"] if case["case_id"] == case_id),
            None,
        )
        return self._copy(item)

    async def insert_investigation_memo(
        self, case_id: str, memo: dict[str, Any]
    ) -> None:
        async with self._lock:
            case = next(
                case for case in self._data["cases"] if case["case_id"] == case_id
            )
            case.setdefault("investigation_memos", []).append(self._copy(memo))

    async def create_follow_up_tasks(
        self, case_id: str, tasks: list[dict[str, Any]]
    ) -> None:
        async with self._lock:
            case = next(
                case for case in self._data["cases"] if case["case_id"] == case_id
            )
            case["follow_up_tasks"] = self._copy(tasks)

    async def update_case_status(self, case_id: str, status: str) -> None:
        async with self._lock:
            case = next(
                case for case in self._data["cases"] if case["case_id"] == case_id
            )
            case["status"] = status
            for alert in self._data["alerts"]:
                if alert["case_id"] == case_id:
                    alert["status"] = status

    async def reset(self) -> None:
        async with self._lock:
            self._data = copy.deepcopy(self._seed)

