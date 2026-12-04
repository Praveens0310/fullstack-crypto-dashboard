import { useEffect, useState } from 'react'
import { computeSummary, fetchMarkets } from './api'
import type { DataSource } from './api'
import type { Coin, MarketSummary } from './types'
import SummaryCards from './components/SummaryCards'
import CoinTable from './components/CoinTable'
import MoversList from './components/MoversList'
import { formatTime } from './utils/format'

export default function App() {
  const [coins, setCoins] = useState<Coin[]>([])
  const [summary, setSummary] = useState<MarketSummary | null>(null)
  const [source, setSource] = useState<DataSource>('live')
  const [fetchedAt, setFetchedAt] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    fetchMarkets(20)
      .then(({ coins: data, source: src, fetchedAt: ts }) => {
        if (cancelled) return
        setCoins(data)
        setSummary(computeSummary(data, ts))
        setSource(src)
        setFetchedAt(ts)
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load market data')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <main className="page">
      <header>
        <h1>Crypto Market Dashboard</h1>
        <p className="subtitle">
          Top 20 crypto assets by market cap — prices, 24h change, volume and a
          liquidity (turnover) proxy. Data: CoinGecko public API.
        </p>
        <p className="source">
          {loading
            ? 'Loading…'
            : source === 'live'
              ? `Live data · updated ${formatTime(fetchedAt)}`
              : `Showing the bundled snapshot from ${formatTime(fetchedAt)} — the live API was unreachable`}
        </p>
      </header>

      {loading && <p>Loading market data…</p>}
      {error && <p className="error">Could not load market data: {error}</p>}
      {!loading && !error && summary && (
        <>
          <SummaryCards summary={summary} />
          <MoversList movers={summary.big_movers} />
          <CoinTable coins={coins} />
        </>
      )}

      <footer>
        <p>
          “Liquidity” here is 24h volume / market cap — a turnover proxy, not
          order-book depth. Market data only — nothing here is investment
          advice. The same data is served by the FastAPI backend in this repo
          (<code>backend/</code>); the API falls back to the same snapshot
          when CoinGecko is unreachable.
        </p>
      </footer>
    </main>
  )
}
