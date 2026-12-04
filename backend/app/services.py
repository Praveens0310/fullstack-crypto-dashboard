"""Business logic layer.

Design patterns used here:

- **Factory** — ``RepositoryFactory`` builds the ``CoinRepository`` for a
  named source (``"live"`` or ``"snapshot"``), so callers never construct a
  concrete repository themselves.
- **Observer** — ``MarketService`` notifies registered ``AlertObserver``s
  whenever a summary contains big movers (>= 5% in 24h). Observers only
  observe; they never change the data.
- The service also owns a small TTL cache so repeated requests inside the
  cache window do not re-hit the upstream API.
"""

import logging
import time
from typing import Protocol

from .config import Settings
from .models import Coin, MarketSummary
from .repositories import (
    CoinGeckoRepository,
    CoinRepository,
    SnapshotFileRepository,
)

logger = logging.getLogger(__name__)

MOVER_THRESHOLD_PCT = 5.0
HIGH_TURNOVER = 0.10


class RepositoryFactory:
    """Factory: build the repository for a named data source."""

    @staticmethod
    def create(source: str, settings: Settings) -> CoinRepository:
        if source == "live":
            return CoinGeckoRepository(settings)
        if source == "snapshot":
            return SnapshotFileRepository(settings.snapshot_path)
        raise ValueError(f"Unknown market source: {source!r} (want 'live' or 'snapshot')")


class AlertObserver(Protocol):
    """Observer: called when a market summary contains big movers."""

    def on_big_movers(self, movers: list[Coin]) -> None: ...


class LoggingAlertObserver:
    """Observer that logs big movers (the default production observer)."""

    def on_big_movers(self, movers: list[Coin]) -> None:
        for coin in movers:
            logger.warning(
                "Big mover: %s (%s) %s%% in 24h",
                coin.name,
                coin.symbol,
                coin.price_change_24h_pct,
            )


def to_coin(asset: dict) -> Coin:
    """Build a ``Coin`` model from one canonical asset dict."""
    market_cap = asset.get("market_cap_usd") or 0
    volume = asset.get("volume_24h_usd") or 0
    change = asset.get("price_change_24h_pct")
    turnover = asset.get("liquidity_turnover_24h")
    if turnover is None:
        turnover = round(volume / market_cap, 4) if market_cap else 0.0
    return Coin(
        id=asset["id"],
        symbol=asset.get("symbol", ""),
        name=asset.get("name", ""),
        rank=asset.get("rank"),
        price_usd=asset.get("price_usd"),
        market_cap_usd=market_cap,
        volume_24h_usd=volume,
        high_24h_usd=asset.get("high_24h_usd"),
        low_24h_usd=asset.get("low_24h_usd"),
        price_change_24h_pct=change,
        turnover_24h=turnover,
        is_big_mover=change is not None and abs(change) >= MOVER_THRESHOLD_PCT,
        fetched_at=asset.get("fetched_at"),
    )


class MarketService:
    """Market data service: repository-backed, cached, observable."""

    def __init__(
        self,
        primary: CoinRepository,
        fallback: CoinRepository | None = None,
        observers: list[AlertObserver] | None = None,
        cache_ttl_seconds: int = 300,
    ):
        self._primary = primary
        self._fallback = fallback
        self._observers = list(observers or [])
        self._cache_ttl = cache_ttl_seconds
        self._cache: dict[int, tuple[float, list[Coin], str]] = {}

    def subscribe(self, observer: AlertObserver) -> None:
        self._observers.append(observer)

    def _load(self, limit: int) -> tuple[list[Coin], str]:
        now = time.time()
        cached = self._cache.get(limit)
        if cached and now - cached[0] < self._cache_ttl:
            return cached[1], cached[2]
        try:
            assets, fetched_at = self._primary.get_markets(limit)
        except Exception:
            if self._fallback is None:
                raise
            logger.warning("Primary market source failed; falling back to snapshot")
            assets, fetched_at = self._fallback.get_markets(limit)
        coins = [to_coin(a) for a in assets]
        self._cache[limit] = (now, coins, fetched_at)
        return coins, fetched_at

    def get_coins(self, limit: int = 20) -> list[Coin]:
        coins, _ = self._load(limit)
        return coins

    def get_coin(self, coin_id: str) -> Coin | None:
        coins, _ = self._load(20)
        for coin in coins:
            if coin.id == coin_id:
                return coin
        return None

    def get_summary(self, limit: int = 20) -> MarketSummary:
        coins, fetched_at = self._load(limit)
        with_change = [c for c in coins if c.price_change_24h_pct is not None]
        movers = [c for c in coins if c.is_big_mover]
        summary = MarketSummary(
            total_market_cap_usd=sum(c.market_cap_usd for c in coins),
            total_volume_24h_usd=sum(c.volume_24h_usd for c in coins),
            coins_tracked=len(coins),
            top_gainer=max(with_change, key=lambda c: c.price_change_24h_pct)
            if with_change
            else None,
            top_loser=min(with_change, key=lambda c: c.price_change_24h_pct)
            if with_change
            else None,
            big_movers=movers,
            high_turnover=[c for c in coins if c.turnover_24h >= HIGH_TURNOVER],
            fetched_at=fetched_at,
        )
        if movers:
            for observer in self._observers:
                observer.on_big_movers(movers)
        return summary
