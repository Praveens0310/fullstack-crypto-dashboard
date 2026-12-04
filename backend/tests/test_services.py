"""Service-layer tests: Factory, Singleton, fallback, summary math."""


from app.config import Settings
from app.repositories import CoinGeckoRepository, SnapshotFileRepository
from app.services import MarketService, RepositoryFactory, to_coin


def test_factory_creates_live_repo(settings):
    repo = RepositoryFactory.create("live", settings)
    assert isinstance(repo, CoinGeckoRepository)


def test_factory_creates_snapshot_repo(settings):
    repo = RepositoryFactory.create("snapshot", settings)
    assert isinstance(repo, SnapshotFileRepository)


def test_factory_rejects_unknown_source(settings):
    import pytest

    with pytest.raises(ValueError):
        RepositoryFactory.create("bogus", settings)


def test_settings_is_singleton(settings):
    assert Settings() is Settings()


def test_to_coin_computes_turnover_when_missing():
    coin = to_coin(
        {
            "id": "test",
            "symbol": "TST",
            "name": "Test",
            "market_cap_usd": 1000,
            "volume_24h_usd": 150,
            "price_change_24h_pct": 6.0,
        }
    )
    assert coin.turnover_24h == 0.15
    assert coin.is_big_mover is True


def test_to_coin_flags_big_mover_threshold():
    assert to_coin({"id": "a", "price_change_24h_pct": 5.0}).is_big_mover is True
    assert to_coin({"id": "b", "price_change_24h_pct": 4.99}).is_big_mover is False
    assert to_coin({"id": "c", "price_change_24h_pct": -5.0}).is_big_mover is True
    assert to_coin({"id": "d"}).is_big_mover is False


def test_service_falls_back_to_snapshot_when_primary_fails(snapshot_repo):
    class FailingRepo:
        def get_markets(self, limit):
            raise ConnectionError("API down")

    service = MarketService(FailingRepo(), fallback=snapshot_repo)
    coins = service.get_coins()
    assert len(coins) == 20
    assert coins[0].id == "bitcoin"


def test_summary_totals_are_sums(service):
    summary = service.get_summary()
    coins = service.get_coins()
    assert summary.total_market_cap_usd == sum(c.market_cap_usd for c in coins)
    assert summary.total_volume_24h_usd == sum(c.volume_24h_usd for c in coins)
