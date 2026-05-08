const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatCurrency(value) {
  return currency.format(Number(value || 0)).replace(/\s/g, ' ')
}

export default function RecentTransactionTable({ transactions, loading }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Time</th>
            <th>Transaction</th>
            <th>Product</th>
            <th>Qty</th>
            <th>Subtotal</th>
          </tr>
        </thead>
        <tbody>
          {loading ? (
            Array.from({ length: 6 }).map((_, idx) => (
              <tr key={idx}>
                <td><span className="skeleton-line short" /></td>
                <td><span className="skeleton-line" /></td>
                <td><span className="skeleton-line wide" /></td>
                <td><span className="skeleton-line short" /></td>
                <td><span className="skeleton-line" /></td>
              </tr>
            ))
          ) : transactions.length === 0 ? (
            <tr>
              <td className="empty-cell" colSpan="5">
                <strong>No sales yet</strong>
                <span>Input your first transaction to start live analytics.</span>
              </td>
            </tr>
          ) : transactions.map((tx) => (
            <tr key={tx.id}>
              <td>
                <strong>{new Date(tx.created_at).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })}</strong>
                <span>{new Date(tx.created_at).toLocaleDateString('id-ID')}</span>
              </td>
              <td>
                <strong>{tx.transaction_code}</strong>
                <span>ID {tx.id}</span>
              </td>
              <td>
                <strong>{tx.product?.product_name || `#${tx.product_id}`}</strong>
                <span>{tx.product?.category || '—'}</span>
              </td>
              <td>{tx.quantity}</td>
              <td>
                <strong>{formatCurrency(tx.subtotal)}</strong>
                <span>@ {formatCurrency(tx.unit_price)}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

