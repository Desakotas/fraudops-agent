from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    data_mode: str
    seed_path: Path
    gemini_model: str
    genai_backend: str
    google_cloud_project: str | None
    google_cloud_location: str
    google_api_key: str | None
    mongodb_database: str
    mcp_connection_string: str | None
    mcp_server_url: str | None
    mcp_auth_token: str | None
    frontend_origin: str
    hosted_mode: bool
    api_shared_secret: str | None

    @classmethod
    def from_env(cls) -> "Settings":
        backend_root = Path(__file__).resolve().parents[1]
        configured_seed = os.getenv("SEED_PATH")
        if configured_seed:
            configured_path = Path(configured_seed).expanduser()
            seed_path = (
                configured_path
                if configured_path.is_absolute()
                else PROJECT_ROOT / configured_path
            )
        else:
            seed_path = backend_root / "data" / "seed.json"
        return cls(
            data_mode=os.getenv("DATA_MODE", "synthetic").lower(),
            seed_path=seed_path,
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
            genai_backend=os.getenv("GENAI_BACKEND", "vertex").lower(),
            google_cloud_project=os.getenv("GOOGLE_CLOUD_PROJECT") or None,
            google_cloud_location=os.getenv(
                "GOOGLE_CLOUD_LOCATION", "global"
            ),
            google_api_key=os.getenv("GOOGLE_API_KEY") or None,
            mongodb_database=os.getenv("MONGODB_DATABASE", "fraudops"),
            mcp_connection_string=os.getenv("MDB_MCP_CONNECTION_STRING") or None,
            mcp_server_url=os.getenv("MDB_MCP_SERVER_URL") or None,
            mcp_auth_token=os.getenv("MCP_AUTH_TOKEN") or None,
            frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:3000"),
            hosted_mode=os.getenv("HOSTED_MODE", "false").lower()
            in {"1", "true", "yes"},
            api_shared_secret=os.getenv("API_SHARED_SECRET") or None,
        )
