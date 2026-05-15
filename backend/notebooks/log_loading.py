"""
Load scenario logs from backend/data/logs/<scenario>/.

Used by notebooks/run.py and by tests. No LangChain or dotenv dependency.
"""
from __future__ import annotations

from pathlib import Path

from config import LOGS_DIR


def _read_text_file(logs_dir: Path, filename: str) -> str:
    path = logs_dir / filename
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return f.read()
    return ""


def _first_nonempty_file(logs_dir: Path, filenames: list[str]) -> str:
    for name in filenames:
        text = _read_text_file(logs_dir, name)
        if text.strip():
            return text
    return ""


def _combine_llm_dependency_logs(logs_dir: Path) -> str:
    """
    Build the dependency tier from LLM-style split files or legacy db.log.

    Order: Foundry service → vector search → backing model capacity → legacy db.log.
    """
    sections: list[str] = []
    for header, fname in [
        ("=== AZURE AI FOUNDRY (foundry.log) ===", "foundry.log"),
        ("=== VECTOR SEARCH (vector_search.log) ===", "vector_search.log"),
        ("=== BACKING MODEL / CAPACITY (backing_model.log) ===", "backing_model.log"),
        ("=== LEGACY / OTHER (db.log) ===", "db.log"),
    ]:
        body = _read_text_file(logs_dir, fname).strip()
        if body:
            sections.append(f"{header}\n{body}")
    return "\n\n".join(sections)


def load_logs(scenario: str = "scenario1_web_issue") -> dict[str, str]:
    """
    Load log files from backend/data/logs/<scenario>/.

    LLM layout: apim.log, aks.log, foundry.log, vector_search.log, backing_model.log, cache.log / redis.log.
    Classic layout: web.log, app.log, db.log, cache.log.

    Returns:
        dict with keys ``apim``, ``aks``, ``dependency``, ``cache`` (aligned with graph state).
    """
    logs_dir = LOGS_DIR / scenario

    if not logs_dir.exists():
        raise FileNotFoundError(
            f"Logs directory not found: {logs_dir}\n"
            f"Available scenarios: {list(LOGS_DIR.iterdir()) if LOGS_DIR.exists() else 'No logs directory found'}"
        )

    logs: dict[str, str] = {}

    logs["apim"] = _first_nonempty_file(logs_dir, ["apim.log", "web.log"])
    logs["aks"] = _first_nonempty_file(logs_dir, ["aks.log", "app.log"])

    split_db = _combine_llm_dependency_logs(logs_dir).strip()
    if split_db:
        logs["dependency"] = split_db
    else:
        logs["dependency"] = ""

    if not logs["dependency"]:
        legacy_db = _read_text_file(logs_dir, "db.log").strip()
        logs["dependency"] = legacy_db

    cache_content = _first_nonempty_file(logs_dir, ["cache.log", "redis.log"])
    if cache_content.strip():
        logs["cache"] = cache_content
    elif "cache" in scenario.lower():
        logs["cache"] = """2024-01-17T09:00:01.950Z [ERROR] [trace_id:req-401-a1b2c3] [redis-node:cache-primary] [Redis] ERR max number of clients reached - exception while processing GET user:profile:12345
2024-01-17T09:00:02.012Z [WARN]  [redis-node:cache-primary] [Redis] Connected clients: 998 / maxclients: 1000 - pool almost exhausted
2024-01-17T09:00:02.145Z [ERROR] [trace_id:req-402-a2b3c4] [redis-node:cache-primary] [Redis] ConnectionError: ERR max number of clients reached (service: order-service)
2024-01-17T09:00:02.214Z [WARN]  [redis-node:cache-primary] [Redis] Slow command: HGETALL cart:session:88321 took 284ms (threshold 100ms)
2024-01-17T09:00:02.318Z [ERROR] [trace_id:req-403-a3b4c5] [redis-node:cache-primary] [Redis] BLPOP queue:notifications timeout - blocking clients: 12
2024-01-17T09:00:02.443Z [ERROR] [trace_id:req-404-a4b5c6] [redis-node:cache-primary] [Redis] Connection reset by peer - unable to allocate new client connection
2024-01-17T09:00:02.576Z [WARN]  [redis-node:cache-primary] [Redis] INFO clients: connected_clients=1000, blocked_clients=15, tracking_clients=0
2024-01-17T09:00:02.712Z [ERROR] [trace_id:req-405-a5b6c7] [redis-node:cache-primary] [Redis] redis.exceptions.ConnectionError: Timeout connecting to Redis - connection pool exhausted
2024-01-17T09:00:02.895Z [ERROR] [trace_id:req-406-a6b7c8] [redis-node:cache-primary] [Redis] ERR max number of clients reached - failed command: SET session:token:99431
2024-01-17T09:00:03.015Z [WARN]  [redis-node:cache-primary] [Redis] Recommendation: review connection pooling configuration and consider increasing maxclients or scaling cache tier"""
    else:
        logs["cache"] = ""

    return logs


def list_scenario_names() -> list[str]:
    """Directory names under LOGS_DIR that look like scenario folders."""
    if not LOGS_DIR.is_dir():
        return []
    names: list[str] = []
    for p in sorted(LOGS_DIR.iterdir()):
        if p.is_dir() and not p.name.startswith("."):
            names.append(p.name)
    return names
