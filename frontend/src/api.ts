/**
 * Data layer: live CoinGecko fetch with a bundled-snapshot fallback.
 *
 * The live call uses the same public endpoint as the original tracker
 * (tracker.py) and the FastAPI backend. When the API is unreachable or
 * rate-limited, the dashboard falls back to the bundled snapshot — the
 * real 29 Nov 2026 run (20 assets) copied from the crypto-market-tracker
 * repo — and says so on screen instead of failing silently.
 */

import snapshot from './data/snapshot.json'
import type { Coin, MarketSummary } from './types'
import { HIGH_TURNOVER, MOVER_THRESHOLD_PCT } from './types'

const API_URL = 'https://api.coingecko.com/api/v3/coins/markets'

export type DataSource = 'live' | 'snapshot'

interface SnapshotFile {
  fetched_at: string
  assets: Record<string, unknown>[]
}

function toCoin(asset: Record<string, unknown>): Coin {
  const marketCap = (asset['market_cap_usd'] as number) || 0
  const volume = (asset['volume_24h_usd'] as number) || 0
  const change = (asset['price_change_24h_pct'] as number | null) ?? null
  const turnover = (asset['liquidity_turnover_24h'] as number | undefined) ??
    (marketCap ? volume / marketCap : 0)
  return {
    id: asset['id'] as string,
    symbol: asset['symbol'] as string,
    name: asset['name'] as string,
    rank: (asset['rank'] as number | null) ?? null,
    price_usd: (asset['price_usd'] as number | null) ?? null,
    market_cap_usd: marketCap,
    volume_24h_usd: volume,
    high_24h_usd: (asset['high_24h_usd'] as number | null) ?? null,
    low_24h_usd: (asset['low_24h_usd'] as number | null) ?? null,
    price_change_24h_pct: change,
    turnover_24h: turnover,
    is_big_mover: change !== null && Math.abs(change) >= MOVER_THRESHOLD_PCT,
    fetched_at: (asset['fetched_at'] as string | null) ?? null,
  }
}

function normaliseCoingecko(raw: Record<string, unknown>, fetchedAt: string): Coin {
  const marketCap = (raw['market_cap'] as number) || 0
  const volume = (raw['total_volume'] as number) || 0
  const change = (raw['price_change_percentage_24h'] as number | null) ?? null
  return toCoin({
    id: raw['id'],
    symbol: String(raw['symbol'] ?? '').toUpperCase(),
    name: raw['name'],
    rank: raw['market_cap_rank'],
    price_usd: raw['current_price'],
    market_cap_usd: marketCap,
    volume_24h_usd: volume,
    high_24h_usd: raw['high_24h'],
    low_24h_usd: raw['low_24h'],
    price_change_24h_pct: change === null ? null : Math.round(change * 100) / 100,
    liquidity_turnover_24h: marketCap ? volume / marketCap : 0,
    fetched_at: fetchedAt,
  })
}

export function computeSummary(coins: Coin[], fetchedAt: string | null): MarketSummary {
  const withChange = coins.filter((c) => c.price_change_24h_pct !== null)
  return {
    total_market_cap_usd: coins.reduce((s, c) => s + c.market_cap_usd, 0),
    total_volume_24h_usd: coins.reduce((s, c) => s + c.volume_24h_usd, 0),
    coins_tracked: coins.length,
    top_gainer: withChange.length
      ? withChange.reduce((a, b) =>
          (b.price_change_24h_pct as number) > (a.price_change_24h_pct as number) ? b : a)
      : null,
    top_loser: withChange.length
      ? withChange.reduce((a, b) =>
          (b.price_change_24h_pct as number) < (a.price_change_24h_pct as number) ? b : a)
      : null,
    big_movers: coins.filter((c) => c.is_big_mover),
    high_turnover: coins.filter((c) => c.turnover_24h >= HIGH_TURNOVER),
    fetched_at: fetchedAt,
  }
}

export async function fetchMarkets(limit = 20): Promise<{ coins: Coin[]; source: DataSource; fetchedAt: string | null }> {
  try {
    const params = new URLSearchParams({
      vs_currency: 'usd',
      order: 'market_cap_desc',
      per_page: String(limit),
      page: '1',
      sparkline: 'false',
      price_change_percentage: '24h',
    })
    const resp = await fetch(`${API_URL}?${params.toString()}`)
    if (!resp.ok) throw new Error(`CoinGecko HTTP ${resp.status}`)
    const raw = (await resp.json()) as Record<string, unknown>[]
    const fetchedAt = new Date().toISOString()
    const coins = raw.map((c) => normaliseCoingecko(c, fetchedAt))
    return { coins, source: 'live', fetchedAt }
  } catch {
    const file = snapshot as unknown as SnapshotFile
    const coins = file.assets.slice(0, limit).map(toCoin)
    return { coins, source: 'snapshot', fetchedAt: file.fetched_at }
  }
}
