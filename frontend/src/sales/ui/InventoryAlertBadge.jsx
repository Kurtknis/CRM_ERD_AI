export default function InventoryAlertBadge({ stock }) {
  const value = Number(stock ?? 0)
  const level = value <= 0 ? 'critical' : value <= 10 ? 'low' : 'ok'

  const label = level === 'critical' ? 'Out of stock' : level === 'low' ? 'Low stock' : 'In stock'

  return (
    <span className={`status-pill status-${level}`}>
      {label} • {value}
    </span>
  )
}

