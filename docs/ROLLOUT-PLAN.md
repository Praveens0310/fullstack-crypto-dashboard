# Deployment & Rollout Plan — Full-Stack Crypto Dashboard

A plan for a real, shipped system — not a template. It describes how this
repo is deployed today, how a new release goes out, what breaks and what
happens then, and what is **not** yet in place. Anything marked "not yet"
is a gap, not a feature.

## 1. The system, in one paragraph

Two components, deployed independently:

| Component | Tech | Lives at | Deploy state |
| --- | --- | --- | --- |
| Frontend | React 19 + TypeScript, Vite | https://praveens0310.github.io/fullstack-crypto-dashboard/ | **Live** on GitHub Pages (`gh-pages` branch, built `dist/` only) |
| Backend | FastAPI + Pydantic v2, Uvicorn | `http://127.0.0.1:8000` | **Local only** — no public host, no paid tier |

Both components read the same upstream data: the CoinGecko public API
(no key). Both fall back to the same bundled snapshot — the real 29 Nov 2026
run (20 assets) — when CoinGecko is unreachable or rate-limited, and both
say so instead of failing silently. The frontend talks to CoinGecko
**directly from the browser**; it does not call the FastAPI backend in
production. The backend is a standalone API over the same data, verified
locally (20/20 pytest tests, deterministic, no network).

## 2. Environments

| Environment | Frontend | Backend | Data source |
| --- | --- | --- | --- |
| **Local dev** | `npm run dev` (Vite dev server) | `uvicorn app.main:app --reload` | CoinGecko live, or `MARKET_SOURCE=snapshot` to force the snapshot |
| **Staging** | *Not set up.* A staging preview would be a second Pages site or a `vite preview` run against the built `dist/` — see §9. | *Not set up.* The backend is run locally and its tests are the gate. | Snapshot fixtures in `backend/tests/fixtures/snapshot.json` |
| **Production** | GitHub Pages, `gh-pages` branch | **None** — the API is not deployed. Any consumer uses the frontend's direct CoinGecko fetch, or runs the API locally. | CoinGecko live, snapshot fallback |

Staging does not exist yet because there is only one deployment target per
component and no CI pipeline to build a second one. That is a known gap
(§9), not an oversight in this document.

## 3. Frontend deploy path (production, as it runs today)

1. `cd frontend && npm run build` — this runs `tsc -b` (strict type-check)
   **and then** `vite build`. The type-check is the gate: a type error fails
   the build before any artifact exists.
2. Verify the output locally before shipping it:
   `npm run preview` and open the page; confirm the summary cards, the
   20-row coin table and the big-movers list render, and that the data-source
   badge reads "live" (or "snapshot" if CoinGecko is down — either is a
   valid render).
3. Deploy the built `dist/` to the `gh-pages` branch (built output only —
   5 files). Pages serves it at the `/fullstack-crypto-dashboard/` base
   path, which is set in `frontend/vite.config.ts`.
4. Confirm the live URL returns HTTP 200 and the JS/CSS assets load.
   (Last verified deploy: HTTP 200, correct title, assets loading.)

There is no CI step in this path: the GitHub Actions deploy workflow was
removed because the token used to push it lacks the `workflow` scope.
Deployment is a manual, two-command step until that scope is available
(§9).

## 4. Backend deploy path (today, and what production would need)

**Today:** the backend is not deployed anywhere. It runs locally:

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload   # docs at http://127.0.0.1:8000/docs
.venv/bin/python -m pytest tests/ -v      # 20 tests, deterministic, no network
```

**What a production host would need** (written from the code, not done yet):

- A host that runs a long-lived Python process (e.g. a free-tier VM or
  PaaS): `uvicorn app.main:app --host 0.0.0.0 --port $PORT` — **without**
  `--reload`.
- Environment variables, all optional with safe defaults in
  `backend/app/config.py` (Singleton `Settings`):
  `MARKET_SOURCE` (`live` default, `snapshot` forces the snapshot),
  `CACHE_TTL_SECONDS` (default 300), `SNAPSHOT_PATH`,
  `COINGECKO_API_URL`, `DEFAULT_LIMIT` (default 20).
- No secrets exist to provision: CoinGecko needs no API key, and there is
  no database. The only file the backend needs besides the code is the
  snapshot at `backend/tests/fixtures/snapshot.json`.
- The HTTP client is built explicitly (`trust_env=False`, explicit proxy
  and CA bundle when the environment sets them) because this VM's
  `no_proxy` list contains bracketed IPv6 entries that httpx's env parsing
  rejects, and its egress proxy terminates TLS with its own CA. On a normal
  host (no proxy, no `SSL_CERT_FILE`) the defaults apply — nothing extra
  to configure.
- There is **no Dockerfile and no container image yet**; a production
  deploy would start from the venv + uvicorn commands above, not from a
  container.

## 5. Interfaces and data contracts

### 5.1 Backend API (FastAPI, `title="Crypto Market API"`, `version="1.0.0"`)

| Endpoint | Contract |
| --- | --- |
| `GET /` | Meta: `{"service": "crypto-market-api", "docs": "/docs", "health": "/health"}` |
| `GET /health` | Liveness: `{"status": "ok"}`. No dependency checks — it answers even if CoinGecko is down, by design. |
| `GET /api/coins?limit=20` | `list[Coin]`; `limit` is clamped to 1–100 server-side. |
| `GET /api/coins/{coin_id}` | One `Coin`; **404** `Unknown coin: {id}` when the id is not in the tracked set. |
| `GET /api/summary` | One `MarketSummary` (totals, top gainer/loser, big movers, high turnover). |
| `GET /api/alerts` | `list[Coin]` — the summary's big movers only (‖24h change‖ ≥ 5%). |
| `GET /docs` | Auto-generated OpenAPI docs (Swagger UI). |

CORS: `allow_origins=["*"]`, methods `GET` only. The API is public and
read-only; there is no auth, no rate-limiting of our own, and no write
endpoint to protect. That is acceptable for a read-only public-data API
and would need revisiting before any write endpoint is added.

### 5.2 Response models (Pydantic v2, `backend/app/models.py`)

- `Coin`: `id`, `symbol`, `name`, `rank` (nullable), `price_usd`
  (nullable), `market_cap_usd`, `volume_24h_usd`, `high_24h_usd` /
  `low_24h_usd` (nullable), `price_change_24h_pct` (nullable),
  `turnover_24h` (24h volume / market cap — a turnover **proxy**, not
  order-book depth), `is_big_mover` (‖24h change‖ ≥ 5%), `fetched_at`.
- `MarketSummary`: `total_market_cap_usd`, `total_volume_24h_usd`,
  `coins_tracked`, `top_gainer` / `top_loser` (nullable `Coin`),
  `big_movers`, `high_turnover` (turnover ≥ 10%), `fetched_at`.

Nullable fields are nullable on purpose: a coin with no price data still
returns a valid `Coin` instead of a 500. The frontend renders the same
shape (`frontend/src/types.ts` mirrors these models).

### 5.3 Upstream contract — CoinGecko (the only external dependency)

- Request: `GET https://api.coingecko.com/api/v3/coins/markets` with
  `vs_currency=usd`, `order=market_cap_desc`, `per_page=<limit>`,
  `page=1`, `sparkline=false`, `price_change_percentage=24h`.
- Response field mapping (`backend/app/repositories.py::normalise_coingecko`,
  mirrored in `frontend/src/api.ts`): `market_cap` → `market_cap_usd`,
  `total_volume` → `volume_24h_usd`, `current_price` → `price_usd`,
  `price_change_percentage_24h` → `price_change_24h_pct` (rounded to 2dp
  on the frontend), `market_cap_rank` → `rank`, `high_24h` / `low_24h`
  unchanged. `turnover_24h` is **derived** (volume / market cap), never
  taken from the upstream.
- There is no versioned URL prefix on our own API yet (`/api/...`, not
  `/api/v1/...`). The FastAPI `version="1.0.0"` is metadata only. A
  breaking change to `Coin` or `MarketSummary` would therefore need a
  versioned prefix added **before** it ships — see §7, step 2.

### 5.4 Snapshot contract

- `backend/tests/fixtures/snapshot.json` and `frontend/src/data/snapshot.json`
  hold the same real 29 Nov 2026 run: `{fetched_at, assets: [...]}` with
  canonical fields (`id`, `symbol`, `name`, `rank`, `price_usd`,
  `market_cap_usd`, `volume_24h_usd`, `high_24h_usd`, `low_24h_usd`,
  `price_change_24h_pct`, `liquidity_turnover_24h`, `fetched_at`).
- The snapshot is **data, not a mock**: both the backend tests and the
  frontend fallback read it, and the UI shows its `fetched_at` date so a
  viewer can tell the numbers are from 29 Nov 2026, not live.

## 6. Failure modes — what breaks, what happens

| Failure | Detection | Behaviour | User impact |
| --- | --- | --- | --- |
| CoinGecko unreachable (network / DNS) | `httpx` exception in `CoinGeckoRepository`; `fetch()` throws in the browser | Backend: `MarketService` catches the exception and serves the snapshot, logging `Primary market source failed; falling back to snapshot`. Frontend: catches and renders the bundled snapshot | Stale data (29 Nov 2026), clearly labelled with its date — the page never goes blank |
| CoinGecko rate-limited (HTTP 429) | Non-2xx response | Same fallback path as above (`resp.ok` check on the frontend; exception path on the backend) | Same as above. The 300s TTL cache also limits how often we call upstream |
| CoinGecko returns a changed / malformed shape | Pydantic validation on the backend; `normaliseCoingecko` defaults on the frontend | Backend: missing numeric fields default to `0` / `null` via `to_coin`; a wholly unparseable body raises, and the snapshot fallback engages. Frontend: `|| 0` / `?? null` defaults keep the render alive | Degraded numbers rather than a crash; worst case is the snapshot |
| Snapshot file missing or corrupt | File read at startup / on fallback | Backend: the fallback itself raises — the request fails with a 500 rather than silent wrong data. Frontend: the import is bundled at build time, so a missing snapshot fails `npm run build` before anything ships | Loud failure, caught before release (frontend) or surfaced as a 500 (backend) — never silently wrong |
| Bad data shape in our own code | `tsc -b` (frontend), pytest (backend) | Build/test gate fails; nothing is deployed | No user impact |
| GitHub Pages deploy fails | Manual verification step (§3, step 4) | The previous `gh-pages` commit stays live — Pages serves the last good build | Users keep seeing the last good version |
| Backend process dies (local) | Uvicorn exits; `/health` stops answering | Nothing serving on `:8000`; the frontend is unaffected because it fetches CoinGecko directly | API consumers only; the live dashboard keeps working |
| Cache serves stale data | By design | The TTL cache holds a response for 300s per `limit`; a price move inside that window is not visible until the window expires | At most 5 minutes of staleness — acceptable for a dashboard, and the `fetched_at` timestamp shows it |

The governing rule: **degrade to the snapshot, never to a blank page or a
silent wrong number.** Every fallback path labels its data with
`fetched_at`.

## 7. Rollout steps for a new release

Run in order; stop at the first failing step and roll back (§8) instead of
pushing on.

1. **Scope the change.** Decide whether it touches the frontend only, the
   backend only, or the shared contract (`Coin` / `MarketSummary` /
   snapshot shape). A contract change needs step 2; a one-sided change
   does not.
2. **Contract change only:** if a response field is added, removed or
   renamed, add a versioned prefix (`/api/v1/...`) **before** changing the
   models, and keep the old shape serving until the frontend is updated.
   Never ship a breaking model change and a frontend change in the same
   unverified step.
3. **Backend:** run `python -m pytest tests/ -v` — all 20 tests must pass.
   Then run the live smoke test: start Uvicorn, hit `/health`,
   `/api/coins`, `/api/summary` and `/docs`, and confirm 200s. Confirm
   the snapshot fallback works by running once with
   `MARKET_SOURCE=snapshot`.
4. **Frontend:** run `npm run build` (type-check + build). Run
   `npm run preview` and check the page renders with the data-source
   badge correct. If the change touches the data layer, confirm the
   snapshot fallback renders by blocking the network in the browser.
5. **Deploy the frontend** per §3 (build → verify → push `dist/` to
   `gh-pages` → confirm the live URL returns 200 and assets load).
6. **Deploy the backend** — today this means: nothing to deploy (local
   only). If a host exists by then, deploy per §4 and verify `/health`
   on the host before announcing anything.
7. **Post-deploy check (5 minutes):** open the live dashboard, confirm
   the summary cards and table render, confirm the data-source badge, and
   (backend only) confirm `/health` answers. Check the logs for the
   fallback warning — if it appears, CoinGecko is down and the site is
   correctly on snapshot; note it, do not "fix" it by redeploying.
8. **Record it:** note the release in the repo (commit message / README
   "Verified results" section) with what changed and what was verified.

## 8. Rollback plan

| Component | Rollback | Time to recover |
| --- | --- | --- |
| Frontend | Re-push the previous good `dist/` to the `gh-pages` branch (or `git revert` the deploy commit). Pages serves the last pushed build, so the previous version is back as soon as the push lands. | Minutes |
| Backend (local) | `git revert` the change and restart Uvicorn. If the bad release was a config mistake, set `MARKET_SOURCE=snapshot` and restart — the API serves correct (stale) data while the fix is made. | Minutes |
| Data (upstream) | No rollback needed: the snapshot fallback is automatic. If CoinGecko changes its response shape, the fallback engages and the fix is a code change to `normalise_coingecko` / `normaliseCoingecko`, shipped via the normal frontend/backend rollout. | Automatic |
| Contract | If a breaking model change shipped by mistake, revert the model change and redeploy the previous version (§7 steps 3–5). The versioned-prefix rule in §7 step 2 exists so this should not be needed. | Minutes |

## 9. What is NOT yet in place

Honest list — these are real gaps, and this plan does not pretend
otherwise:

- **No CI deploy pipeline.** The GitHub Actions workflow was removed
  because the token lacks the `workflow` scope. Deploys are manual until
  that scope is available; when it is, the pipeline should be: push to
  `main` → `npm run build` → deploy `dist/` to `gh-pages` automatically.
- **No staging environment.** There is no second deployment target; the
  local dev server and `vite preview` are the only pre-production checks.
- **No public backend host.** The API runs locally only. Until it has a
  host, "backend rollout" means "verified locally".
- **No Dockerfile / container image.** A production backend deploy would
  start from venv + Uvicorn, not a container.
- **No monitoring or alerting.** Beyond the `LoggingAlertObserver` log
  lines and the fallback warning log, there is no uptime monitor, no
  error-rate alert and no dashboard for the API itself. The minimum useful
  addition would be an uptime check on `/health` plus an alert on the
  fallback warning appearing in logs.
- **No snapshot refresh.** The fallback snapshot is the 29 Nov 2026 run
  and it gets older every day. A refresh job (re-fetch and commit a new
  snapshot on a schedule) does not exist yet; until it does, a long
  CoinGecko outage means serving increasingly stale data, labelled with
  its date.
- **No auth or rate-limiting on our own API.** Acceptable today (public,
  read-only, no writes) and must be revisited before any write endpoint.

## 10. How to verify this plan

- Frontend deploy path: run §3 steps 1–2 locally; the live URL is already
  serving the current build.
- Backend paths: run §4 locally; the 20 pytest tests are deterministic
  and need no network.
- Failure modes: force the fallback with `MARKET_SOURCE=snapshot`
  (backend) or by blocking network access in the browser (frontend) and
  confirm the snapshot renders with its date shown.
