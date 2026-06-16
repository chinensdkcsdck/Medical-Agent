from __future__ import annotations

import json
import time
from copy import deepcopy
from typing import Any

from app.core.config import settings

try:
    import redis
except Exception:  # pragma: no cover - allows the app to run before deps are installed.
    redis = None


_MEMORY_STORE: dict[str, tuple[dict[str, Any], float | None]] = {}
_REDIS_CLIENT = None
_NEXT_REDIS_RETRY_AT = 0.0


def _session_key(session_id: str) -> str:
    return f"{settings.session_key_prefix}:{session_id}"


def _get_redis_client():
    global _REDIS_CLIENT, _NEXT_REDIS_RETRY_AT
    if redis is None:
        return None
    if _REDIS_CLIENT is not None:
        return _REDIS_CLIENT
    if _NEXT_REDIS_RETRY_AT > time.time():
        return None

    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
        client.ping()
    except Exception:
        _NEXT_REDIS_RETRY_AT = time.time() + 5
        return None

    _REDIS_CLIENT = client
    return _REDIS_CLIENT


def get_session_data(session_id: str) -> dict[str, Any] | None:
    key = _session_key(session_id)
    client = _get_redis_client()
    if client is not None:
        try:
            raw = client.get(key)
            return json.loads(raw) if raw else None
        except Exception:
            _drop_redis_client()

    cached = _MEMORY_STORE.get(key)
    if cached is None:
        return None

    value, expires_at = cached
    if expires_at is not None and expires_at < time.time():
        _MEMORY_STORE.pop(key, None)
        return None
    return deepcopy(value)


def set_session_data(session_id: str, data: dict[str, Any]) -> None:
    key = _session_key(session_id)
    ttl = settings.session_ttl_seconds
    client = _get_redis_client()
    if client is not None:
        try:
            client.set(key, json.dumps(data, ensure_ascii=False), ex=ttl)
            return
        except Exception:
            _drop_redis_client()

    expires_at = time.time() + ttl if ttl > 0 else None
    _MEMORY_STORE[key] = (deepcopy(data), expires_at)


def delete_session(session_id: str) -> None:
    key = _session_key(session_id)
    client = _get_redis_client()
    if client is not None:
        try:
            client.delete(key)
            return
        except Exception:
            _drop_redis_client()
    _MEMORY_STORE.pop(key, None)


def _drop_redis_client() -> None:
    global _REDIS_CLIENT, _NEXT_REDIS_RETRY_AT
    _REDIS_CLIENT = None
    _NEXT_REDIS_RETRY_AT = time.time() + 5
