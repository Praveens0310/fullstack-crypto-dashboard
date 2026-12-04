import type { Coin } from '../types'
import { formatPct, formatPrice } from '../utils/format'

export default function MoversList({ movers }: { movers: Coin[] }) {
  return (
    <section aria-label="Big movers">
      <h2>Big movers (≥5% in 24h)</h2>
      {movers.length === 0 ? (
        <p>No asset moved 5% or more in the last 24 hours.</p>
      ) : (
        <ul className="movers">
          {movers.map((coin) => (
            <li key={coin.id}>
              <strong>
                {coin.name} ({coin.symbol})
              </strong>{' '}
              — {formatPrice(coin.price_usd)},{' '}
              <span className={coin.price_change_24h_pct !== null && coin.price_change_24h_pct >= 0 ? 'up' : 'down'}>
                {formatPct(coin.price_change_24h_pct)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
