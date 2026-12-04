"""Data access layer.

Design pattern used here: **Repository**.
Callers depend only on the ``CoinRepository`` abstraction, never on where the
data comes from. Two implementations exist:

- ``CoinGeckoRepository`` — live data from the CoinGecko public API.
- ``SnapshotFileRepository`` — the last committed snapshot JSON on disk
  (the same file the original tracker wrote on 29 Nov 2026).

Both return asset dicts in one canonical shape, so the service layer never
has to know which source served the request. The service falls back to the
snapshot repository when the live API is unreachable — the same fallback the
original Streamlit dashboard uses.
"""

import json
import os
from abc import ABC, abstractmethod
from pathlib import Path

import httpx

from .config import Settings

# Canonical asset-dict keys returned by every repository.
CANONICAL_KEYS = (
    "id",
    "symbol",
    "name",
    "rank",
    "price_usd",
    "market_cap_usd",
    "volume_24h_usd",
    "high_24h_usd",
    "low_24h_usd",
    "price_change_24h_pct",
    "liquidity_turnover_24h",
    "fetched_at",
)


def normalise_coingecko(raw: dict, fetched_at: str) -> dict:
    """Map one raw CoinGecko market entry onto the canonical asset shape."""
    market_cap = raw.get("market_cap") or 0
    volume = raw.get("total_volume") or 0
    change = raw.get("price_change_percentage_24h")
    return {
        "id": raw["id"],
        "symbol": (raw.get("symbol") or "").upper(),
        "name": raw.get("name"),
        "rank": raw.get("market_cap_rank"),
        "price_usd": raw.get("current_price"),
        "market_cap_usd": market_cap,
        "volume_24h_usd": volume,
        "high_24h_usd": raw.get("high_24h"),
        "low_24h_usd": raw.get("low_24h"),
        "price_change_24h_pct": round(change, 2) if change is not None else None,
        "liquidity_turnover_24h": round(volume / market_cap, 4) if market_cap else 0.0,
        "fetched_at": fetched_at,
    }


class CoinRepository(ABC):
    """Abstraction over a source of market data."""

    @abstractmethod
    def get_markets(self, limit: int) -> tuple[list[dict], str]:
        """Return ``(assets, fetched_at)`` — assets in canonical shape."""


def _build_client() -> httpx.Client:
    """Build an httpx client that works in this VM's egress-proxy setup.

    Two environment quirks, both handled explicitly instead of relying on
    httpx's env parsing:

    - The VM's ``no_proxy`` list contains bracketed IPv6 entries (``[::1]``)
      that httpx's URL parser rejects, so a default client raises
      ``InvalidURL`` at construction. We pass the proxy explicitly when one
      is configured and disable env parsing (``trust_env=False``).
    - The egress proxy terminates TLS with its own CA. httpx's default
      verification bundle does not include it, so we point verification at
      ``SSL_CERT_FILE`` when the environment sets one (this VM does). On a
      machine without that variable, default verification applies.
    """
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    verify = os.environ.get("SSL_CERT_FILE") or True
    return httpx.Client(timeout=30, proxy=proxy, trust_env=False, verify=verify)


class CoinGeckoRepository(CoinRepository):
    """Live market data from the CoinGecko public API (no key needed)."""

    def __init__(self, settings: Settings):
        self._url = settings.coingecko_url

    def get_markets(self, limit: int) -> tuple[list[dict], str]:
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": limit,
            "page": 1,
            "sparkline": False,
            "price_change_percentage": "24h",
        }
        with _build_client() as client:
            resp = client.get(self._url, params=params)
            resp.raise_for_status()
            raw = resp.json()
        from datetime import datetime, timezone

        fetched_at = datetime.now(timezone.utc).isoformat()
        return [normalise_coingecko(c, fetched_at) for c in raw], fetched_at


class SnapshotFileRepository(CoinRepository):
    """Market data from a snapshot JSON file previously written by the tracker."""

    def __init__(self, snapshot_path: str | Path):
        self._path = Path(snapshot_path)

    def get_markets(self, limit: int) -> tuple[list[dict], str]:
        data = json.loads(self._path.read_text())
        assets = data.get("assets", [])
        fetched_at = data.get("fetched_at", "")
        return assets[:limit], fetched_at
