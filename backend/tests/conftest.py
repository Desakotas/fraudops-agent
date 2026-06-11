from __future__ import annotations

from pathlib import Path

import pytest

from app.graph_engine import GraphFeatureEngine
from app.memo_generator import MemoGenerator
from app.repository import SyntheticDataGateway
from app.workflow import FraudOpsWorkflow


@pytest.fixture
def seed_path() -> Path:
    return Path(__file__).resolve().parents[1] / "data" / "seed.json"


@pytest.fixture
def gateway(seed_path: Path) -> SyntheticDataGateway:
    return SyntheticDataGateway(seed_path)


@pytest.fixture
def workflow(gateway: SyntheticDataGateway) -> FraudOpsWorkflow:
    return FraudOpsWorkflow(
        gateway=gateway,
        graph_engine=GraphFeatureEngine(),
        memo_generator=MemoGenerator(
            backend="developer",
            api_key=None,
            model="gemini-test",
            project=None,
            location="global",
        ),
    )
