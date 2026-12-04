# Full-Stack Crypto Dashboard

A full-stack rebuild of the crypto market tracker dashboard: a **React +
TypeScript** frontend (Vite) and a **FastAPI** backend (Python), over the
same data as
[crypto-market-tracker](https://github.com/Praveens0310/crypto-market-tracker)
— top 20 crypto assets by market cap, with prices, 24h change, volume and a
liquidity (turnover) proxy.

Built as a skills project for a full-stack role: React + TypeScript on the
frontend, FastAPI on the backend, and four design patterns implemented and
documented in real code (see below).

## Live demo

- **Frontend (live):** https://praveens0310.github.io/fullstack-crypto-dashboard/
- **Backend:** verified locally only — there is no paid host, so the API is
  **not** deployed. Run it locally (below); interactive docs at
  `http://127.0.0.1:8000/docs`.

## What it does

- Summary cards: total market cap, total 24h volume, assets tracked, top
  gainer/loser, big movers (≥5% in 24h), high-turnover assets (≥10%).
- Coin table: rank, price, 24h change, 24h high/low, volume, market cap,
  turnover, and a ≥5% mover alert.
- Big-movers list.
- Data: CoinGecko public API (no key). If the API is unreachable or
  rate-limited, both the frontend and the backend fall back to the bundled
  snapshot — the real 29 Nov 2026 run (20 assets) from the original tracker
  — and say so on screen instead of failing silently.

## Stack

| Layer    | Tech                                                              |
| -------- | ----------------------------------------------------------------- |
| Frontend | React 19 + TypeScript, Vite, GitHub Pages                         |
| Backend  | FastAPI, Pydantic v2, httpx, pytest, Uvicorn                     |
| Data     | CoinGecko public API, snapshot JSON fallback                      |

## Design patterns (actually used, not just named)

| Pattern        | Where                                                                                 |
| -------------- | ------------------------------------------------------------------------------------- |
| **Repository** | `backend/app/repositories.py` — `CoinRepository` abstraction with `CoinGeckoRepository` (live API) and `SnapshotFileRepository` (snapshot file) implementations. The service never knows which source served the request. |
| **Factory**    | `backend/app/services.py` — `RepositoryFactory.create(source, settings)` builds the repository for a named source (`"live"` / `"snapshot"`). |
| **Singleton**  | `backend/app/config.py` — `Settings` exists once per process; first call builds it from env, later calls return the same object. |
| **Observer**   | `backend/app/services.py` — `MarketService` notifies registered `AlertObserver`s (e.g. `LoggingAlertObserver`) whenever a summary contains big movers. |

## Run it

Frontend:

```bash
cd frontend
npm install
npm run dev      # local dev server
npm run build    # type-check (tsc) + production build
```

Backend:

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload   # docs at http://127.0.0.1:8000/docs
.venv/bin/python -m pytest tests/ -v      # tests
```

Environment variables (all optional): `MARKET_SOURCE` (`live` default,
`snapshot` forces the snapshot), `CACHE_TTL_SECONDS` (default 300),
`SNAPSHOT_PATH`, `COINGECKO_API_URL`, `DEFAULT_LIMIT`.

## Verified results

- Backend: **20/20 pytest tests pass** (API endpoints, service math,
  Factory/Singleton/Observer, cache, snapshot fallback) — run locally,
  deterministic, no network.
- Backend live smoke test: `GET /api/coins`, `/api/summary` and `/docs`
  all return 200; the live CoinGecko fetch was verified returning current
  prices (BTC $51,455 on 4 Dec 2026), with the snapshot fallback verified
  when the API is unreachable.
- Frontend: `npm run build` (tsc strict + Vite) compiles cleanly; the
  production bundle was served locally and the page, JS and CSS all return
  HTTP 200; the deployed GitHub Pages URL was checked live (see above).

## Honest limits

- The FastAPI backend is **not deployed** — it runs locally only. The
  deployed frontend fetches CoinGecko directly from the browser and falls
  back to the bundled snapshot; it does not call this backend.
- Deployment & rollout plan (environments, deploy paths, interfaces and
  data contracts, failure modes, rollout steps, rollback, and what is not
  yet in place): [docs/ROLLOUT-PLAN.md](docs/ROLLOUT-PLAN.md).
- "Liquidity" here is 24h volume / market cap — a turnover proxy, not
  order-book depth, bid–ask spread, or slippage.
- CoinGecko's free public API is rate-limited (roughly 10–30 calls/minute)
  and occasionally slow; both layers fall back to the 29 Nov 2026 snapshot
  when it is unreachable.
- Stablecoins (USDT, USDC) sit in the top 20 by market cap; their prices
  barely move, which is expected.
- Market data only — nothing here is investment advice.
