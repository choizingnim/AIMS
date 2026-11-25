"""Shared HTTP client for CLI commands and agent examples."""

import os
from urllib.parse import urlsplit

import httpx


def client() -> httpx.Client:
    url = os.getenv("SBMS_URL", "http://127.0.0.1:8000")
    key = os.getenv("SBMS_API_KEY", "")
    local = urlsplit(url).hostname in {"localhost", "127.0.0.1", "::1"}
    return httpx.Client(
        base_url=url,
        timeout=300,
        trust_env=not local,
        headers={"Authorization": f"Bearer {key}"} if key else {},
    )
