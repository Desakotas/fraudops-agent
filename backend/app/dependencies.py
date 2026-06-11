from __future__ import annotations

from functools import lru_cache

from app.config import Settings
from app.graph_engine import GraphFeatureEngine
from app.mcp_gateway import MongoMcpGateway
from app.memo_generator import MemoGenerator
from app.repository import DataGateway, SyntheticDataGateway
from app.workflow import FraudOpsWorkflow


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()


@lru_cache
def get_gateway() -> DataGateway:
    settings = get_settings()
    if settings.data_mode == "mcp":
        return MongoMcpGateway(
            database=settings.mongodb_database,
            connection_string=settings.mcp_connection_string,
            server_url=settings.mcp_server_url,
            auth_token=settings.mcp_auth_token,
        )
    return SyntheticDataGateway(settings.seed_path)


@lru_cache
def get_workflow() -> FraudOpsWorkflow:
    settings = get_settings()
    return FraudOpsWorkflow(
        gateway=get_gateway(),
        graph_engine=GraphFeatureEngine(),
        memo_generator=MemoGenerator(
            backend=settings.genai_backend,
            api_key=settings.google_api_key,
            model=settings.gemini_model,
            project=settings.google_cloud_project,
            location=settings.google_cloud_location,
        ),
    )
