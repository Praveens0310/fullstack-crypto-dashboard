import type { MarketSummary } from '../types'
import { formatPct, formatUsd } from '../utils/format'

export default function SummaryCards({ summary }: { summary: MarketSummary }) {
  const cards = [
    { label: 'Total market cap', value: formatUsd(summary.total_market_cap_usd) },
    { label: 'Total 24h volume', value: formatUsd(summary.total_volume_24h_usd) },
    { label: 'Assets tracked', value: String(summary.coins_tracked) },
    {
      label: 'Top gainer (24h)',
      value: summary.top_gainer
        ? `${summary.top_gainer.symbol} ${formatPct(summary.top_gainer.price_change_24h_pct)}`
        : '—',
    },
    {
      label: 'Top loser (24h)',
      value: summary.top_loser
        ? `${summary.top_loser.symbol} ${formatPct(summary.top_loser.price_change_24h_pct)}`
        : '—',
    },
    { label: 'Big movers (≥5% / 24h)', value: String(summary.big_movers.length) },
    { label: 'High turnover (≥10%)', value: String(summary.high_turnover.length) },
  ]
  return (
    <section className="cards" aria-label="Market summary">
      {cards.map((c) => (
        <div className="card" key={c.label}>
          <div className="card-label">{c.label}</div>
          <div className="card-value">{c.value}</div>
        </div>
      ))}
    </section>
  )
}
