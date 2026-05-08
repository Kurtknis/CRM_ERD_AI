export default function LiveActivityFeed({ rows, loading }) {
  if (loading) {
    return (
      <ul className="activity-list" style={{ marginTop: 0 }}>
        {Array.from({ length: 6 }).map((_, idx) => (
          <li key={idx}>
            <span className="skeleton-line wide" />
          </li>
        ))}
      </ul>
    )
  }

  if (!rows || rows.length === 0) {
    return (
      <ul className="activity-list" style={{ marginTop: 0 }}>
        <li>No activity yet. Submit a sale to start the live feed.</li>
      </ul>
    )
  }

  return (
    <ul className="activity-list" style={{ marginTop: 0 }}>
      {rows.map((tx) => (
        <li key={tx.id}>
          <strong>{tx.transaction_code}</strong>
          <span>
            {tx.product?.product_name || `#${tx.product_id}`} • qty {tx.quantity} • {new Date(tx.created_at).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })}
          </span>
        </li>
      ))}
    </ul>
  )
}

