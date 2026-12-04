"""FastAPI entry point for the crypto market API.

Run locally:

    uvicorn app.main:app --reload

Interactive docs: http://127.0.0.1:8000/docs
"""

import os
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings
from .models import Coin, MarketSummary
from .repositories import SnapshotFileRepository
from .services import LoggingAlertObserver, MarketService, RepositoryFactory

app = FastAPI(
    title="Crypto Market API",
    description=(
        "Top crypto assets by market cap: prices, 24h change, volume and a "
        "liquidity (turnover) proxy. Data: CoinGecko public API, falling back "
        "to the last committed snapshot when the API is unreachable."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@lru_cache(maxsize=1)
def get_market_service() -> MarketService:
    """Build the one shared service: Factory-picked repository + fallback."""
    settings = Settings()
    primary = RepositoryFactory.create(settings.market_source, settings)
    fallback = SnapshotFileRepository(settings.snapshot_path)
    return MarketService(
        primary,
        fallback=fallback,
        observers=[LoggingAlertObserver()],
        cache_ttl_seconds=settings.cache_ttl_seconds,
    )


@app.get("/", tags=["meta"])
def root():
    return {"service": "crypto-market-api", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


@app.get("/api/coins", response_model=list[Coin], tags=["market"])
def list_coins(limit: int = 20, service: MarketService = Depends(get_market_service)):
    limit = max(1, min(limit, 100))
    return service.get_coins(limit)


@app.get("/api/coins/{coin_id}", response_model=Coin, tags=["market"])
def get_coin(coin_id: str, service: MarketService = Depends(get_market_service)):
    coin = service.get_coin(coin_id)
    if coin is None:
        raise HTTPException(status_code=404, detail=f"Unknown coin: {coin_id}")
    return coin


@app.get("/api/summary", response_model=MarketSummary, tags=["market"])
def get_summary(service: MarketService = Depends(get_market_service)):
    return service.get_summary()


@app.get("/api/alerts", response_model=list[Coin], tags=["market"])
def get_alerts(service: MarketService = Depends(get_market_service)):
    return service.get_summary().big_movers
