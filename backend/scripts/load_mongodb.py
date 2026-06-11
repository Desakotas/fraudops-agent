from __future__ import annotations

import json
import os
from pathlib import Path

import certifi
from pymongo import MongoClient
from dotenv import load_dotenv

SEED_PATH = Path(__file__).resolve().parents[1] / "data" / "seed.json"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def main() -> None:
    uri = os.environ.get("MDB_MCP_CONNECTION_STRING")
    if not uri:
        raise SystemExit("Set MDB_MCP_CONNECTION_STRING before loading seed data")
    database_name = os.getenv("MONGODB_DATABASE", "fraudops")
    with SEED_PATH.open(encoding="utf-8") as handle:
        seed = json.load(handle)
    client = MongoClient(uri, tlsCAFile=certifi.where())
    database = client[database_name]
    for collection_name in ("alerts", "customers", "accounts", "transactions", "cases"):
        collection = database[collection_name]
        collection.delete_many({})
        documents = seed[collection_name]
        if documents:
            collection.insert_many(documents)
        print(f"Loaded {len(documents):4d} documents into {collection_name}")
    client.close()


if __name__ == "__main__":
    main()
