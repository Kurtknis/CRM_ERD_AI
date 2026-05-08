import InventoryAlertBadge from '../../sales/ui/InventoryAlertBadge.jsx'

export default function LowStockAlert({ products, loading }) {
  if (loading) {
    return (
      <ul className="activity-list" style={{ marginTop: 0 }}>
        {Array.from({ length: 5 }).map((_, idx) => (
          <li key={idx}>
            <span className="skeleton-line wide" />
          </li>
        ))}
      </ul>
    )
  }

  if (!products || products.length === 0) {
    return (
      <ul className="activity-list" style={{ marginTop: 0 }}>
        <li>All products are healthy. No low-stock alerts.</li>
      </ul>
    )
  }

  return (
    <ul className="activity-list" style={{ marginTop: 0 }}>
      {products.map((p) => (
        <li key={p.id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
          <div>
            <strong>{p.product_name}</strong>
            <span>{p.category || '—'}</span>
          </div>
          <InventoryAlertBadge stock={p.stock} />
        </li>
      ))}
    </ul>
  )
}

