"""API tests (TestClient, snapshot-backed service — no network)."""


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_root(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["service"] == "crypto-market-api"


def test_list_coins_default(client):
    resp = client.get("/api/coins")
    assert resp.status_code == 200
    coins = resp.json()
    assert len(coins) == 20
    btc = coins[0]
    assert btc["id"] == "bitcoin"
    assert btc["rank"] == 1
    assert btc["symbol"] == "BTC"
    assert btc["price_usd"] == 59488
    assert btc["price_change_24h_pct"] == -0.4
    assert btc["turnover_24h"] == 0.0101
    assert btc["is_big_mover"] is False


def test_list_coins_limit(client):
    resp = client.get("/api/coins?limit=5")
    assert resp.status_code == 200
    assert len(resp.json()) == 5


def test_get_coin_by_id(client):
    resp = client.get("/api/coins/ethereum")
    assert resp.status_code == 200
    eth = resp.json()
    assert eth["symbol"] == "ETH"
    assert eth["price_usd"] == 1651.64


def test_get_coin_unknown_is_404(client):
    resp = client.get("/api/coins/not-a-coin")
    assert resp.status_code == 404


def test_summary_matches_snapshot(client):
    resp = client.get("/api/summary")
    assert resp.status_code == 200
    s = resp.json()
    assert s["coins_tracked"] == 20
    # Real values from the 29 Nov 2026 snapshot (see crypto-market-tracker).
    assert s["total_market_cap_usd"] == 1961040899998
    assert s["total_volume_24h_usd"] == 48957609454
    assert s["top_gainer"]["price_change_24h_pct"] == 5.69
    assert s["top_loser"]["price_change_24h_pct"] == -2.6
    assert len(s["big_movers"]) == 1
    assert len(s["high_turnover"]) == 1


def test_alerts_only_big_movers(client):
    resp = client.get("/api/alerts")
    assert resp.status_code == 200
    alerts = resp.json()
    assert len(alerts) == 1
    assert alerts[0]["price_change_24h_pct"] == 5.69
    assert alerts[0]["is_big_mover"] is True
