"""Pydantic response models for the crypto market API."""

from pydantic import BaseModel, Field


class Coin(BaseModel):
    """One tracked crypto asset, with the derived fields the dashboard needs."""

    id: str
    symbol: str
    name: str
    rank: int | None = None
    price_usd: float | None = None
    market_cap_usd: float = 0.0
    volume_24h_usd: float = 0.0
    high_24h_usd: float | None = None
    low_24h_usd: float | None = None
    price_change_24h_pct: float | None = None
    # Liquidity proxy: 24h volume / market cap (a turnover proxy, not
    # order-book depth — same definition as the original tracker).
    turnover_24h: float = 0.0
    # True when |24h change| >= 5%.
    is_big_mover: bool = False
    fetched_at: str | None = None


class MarketSummary(BaseModel):
    """Daily roll-up over the tracked assets."""

    total_market_cap_usd: float
    total_volume_24h_usd: float
    coins_tracked: int
    top_gainer: Coin | None = None
    top_loser: Coin | None = None
    big_movers: list[Coin] = Field(default_factory=list)
    high_turnover: list[Coin] = Field(default_factory=list)
    fetched_at: str | None = None
