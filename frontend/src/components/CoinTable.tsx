import type { Coin } from '../types'
import { formatPct, formatPrice, formatTurnover, formatUsd } from '../utils/format'

export default function CoinTable({ coins }: { coins: Coin[] }) {
  return (
    <section aria-label="Tracked assets">
      <h2>Top {coins.length} assets by market cap</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Asset</th>
              <th>Price</th>
              <th>24h change</th>
              <th>24h high / low</th>
              <th>24h volume</th>
              <th>Market cap</th>
              <th>Turnover</th>
              <th>Alert</th>
            </tr>
          </thead>
          <tbody>
            {coins.map((coin) => (
              <tr key={coin.id}>
                <td>{coin.rank ?? '—'}</td>
                <td>
                  <strong>{coin.name}</strong>{' '}
                  <span className="symbol">{coin.symbol}</span>
                </td>
                <td>{formatPrice(coin.price_usd)}</td>
                <td
                  className={
                    coin.price_change_24h_pct === null
                      ? ''
                      : coin.price_change_24h_pct >= 0
                        ? 'up'
                        : 'down'
                  }
                >
                  {formatPct(coin.price_change_24h_pct)}
                </td>
                <td>
                  {formatPrice(coin.high_24h_usd)} / {formatPrice(coin.low_24h_usd)}
                </td>
                <td>{formatUsd(coin.volume_24h_usd)}</td>
                <td>{formatUsd(coin.market_cap_usd)}</td>
                <td>{formatTurnover(coin.turnover_24h)}</td>
                <td>{coin.is_big_mover ? '⚠ ≥5% mover' : ''}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
