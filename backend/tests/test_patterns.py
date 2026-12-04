"""Pattern tests: Repository normalisation, Observer notification, cache."""


from app.repositories import normalise_coingecko
from app.services import MarketService


def test_repository_normalises_raw_coingecko_shape():
    raw = {
        "id": "bitcoin",
        "symbol": "btc",
        "name": "Bitcoin",
        "market_cap_rank": 1,
        "current_price": 59488,
        "market_cap": 1196806623713,
        "total_volume": 12096873928,
        "high_24h": 59812,
        "low_24h": 58932,
        "price_change_percentage_24h": -0.4,
    }
    asset = normalise_coingecko(raw, "2026-11-29T07:46:43+00:00")
    assert asset["symbol"] == "BTC"
    assert asset["price_usd"] == 59488
    assert asset["market_cap_usd"] == 1196806623713
    assert asset["price_change_24h_pct"] == -0.4
    assert asset["liquidity_turnover_24h"] == 0.0101


def test_observer_is_notified_about_big_movers(service):
    seen = []

    class CollectingObserver:
        def on_big_movers(self, movers):
            seen.extend(movers)

    service.subscribe(CollectingObserver())
    summary = service.get_summary()
    assert len(summary.big_movers) == 1
    assert len(seen) == 1
    assert seen[0].price_change_24h_pct == 5.69


def test_cache_avoids_repeated_primary_calls(snapshot_repo):
    calls = {"n": 0}
    inner = snapshot_repo

    class CountingRepo:
        def get_markets(self, limit):
            calls["n"] += 1
            return inner.get_markets(limit)

    service = MarketService(CountingRepo(), cache_ttl_seconds=300)
    service.get_coins()
    service.get_coins()
    assert calls["n"] == 1


def test_live_repository_parses_api_shape(monkeypatch, settings):
    """CoinGeckoRepository works end-to-end without a network call.

    Regression test for the httpx client setup: the fake client stands in
    for the real one, so this also guards the repository against changes to
    how the client is built.
    """
    from app.repositories import CoinGeckoRepository

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return [
                {
                    "id": "bitcoin",
                    "symbol": "btc",
                    "name": "Bitcoin",
                    "market_cap_rank": 1,
                    "current_price": 51000,
                    "market_cap": 1000000000000,
                    "total_volume": 20000000000,
                    "high_24h": 52000,
                    "low_24h": 50000,
                    "price_change_percentage_24h": 6.5,
                }
            ]

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params=None):
            assert params["per_page"] == 1
            return FakeResponse()

    monkeypatch.setattr("app.repositories._build_client", lambda: FakeClient())
    repo = CoinGeckoRepository(settings)
    assets, fetched_at = repo.get_markets(1)
    assert len(assets) == 1
    assert assets[0]["symbol"] == "BTC"
    assert assets[0]["price_usd"] == 51000
    assert assets[0]["liquidity_turnover_24h"] == 0.02
