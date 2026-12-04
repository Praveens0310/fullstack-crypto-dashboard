/** Shared data contract — mirrors the FastAPI backend's Coin/MarketSummary models. */

export interface Coin {
  id: string
  symbol: string
  name: string
  rank: number | null
  price_usd: number | null
  market_cap_usd: number
  volume_24h_usd: number
  high_24h_usd: number | null
  low_24h_usd: number | null
  price_change_24h_pct: number | null
  /** Liquidity proxy: 24h volume / market cap (turnover, not order-book depth). */
  turnover_24h: number
  /** True when |24h change| >= 5%. */
  is_big_mover: boolean
  fetched_at: string | null
}

export interface MarketSummary {
  total_market_cap_usd: number
  total_volume_24h_usd: number
  coins_tracked: number
  top_gainer: Coin | null
  top_loser: Coin | null
  big_movers: Coin[]
  high_turnover: Coin[]
  fetched_at: string | null
}

export const MOVER_THRESHOLD_PCT = 5.0
export const HIGH_TURNOVER = 0.1
