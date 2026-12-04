# Backend — Crypto Market API (FastAPI)

Top crypto assets by market cap: prices, 24h change, volume and a liquidity
(turnover) proxy. Data: CoinGecko public API, falling back to the last
committed snapshot when the API is unreachable.

## Run

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload   # docs at http://127.0.0.1:8000/docs
.venv/bin/python -m pytest tests/ -v      # 20 tests, deterministic, no network
```

## Endpoints

- `GET /health` — liveness.
- `GET /api/coins?limit=20` — tracked assets.
- `GET /api/coins/{coin_id}` — one asset (404 when unknown).
- `GET /api/summary` — totals, top gainer/loser, big movers, high turnover.
- `GET /api/alerts` — assets that moved ≥5% in 24h.

## Layout

- `app/config.py` — `Settings` (Singleton).
- `app/models.py` — Pydantic response models.
- `app/repositories.py` — `CoinRepository` (Repository pattern): live
  CoinGecko vs snapshot file.
- `app/services.py` — `RepositoryFactory` (Factory), `MarketService` with
  TTL cache and `AlertObserver` notification (Observer).
- `app/main.py` — FastAPI app and routes.
- `tests/` — 20 pytest tests; fixtures use the real 29 Nov 2026 snapshot.

## Notes

- The HTTP client is built explicitly (`trust_env=False`, explicit proxy and
  CA bundle when the environment sets them) because this VM's `no_proxy`
  list contains bracketed IPv6 entries that httpx's env parsing rejects, and
  its egress proxy terminates TLS with its own CA. On a normal machine
  (no proxy, no `SSL_CERT_FILE`) the defaults apply.
- Not deployed: there is no paid host, so this API runs locally only.
