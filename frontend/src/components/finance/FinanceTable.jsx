function StatusPill({ value }) {
  return <span className={`status-pill status-${String(value || '').replace(' ', '-')}`}>{value}</span>
}

function FinanceSkeletonRows() {
  return Array.from({ length: 7 }, (_, index) => (
    <tr key={index}>
      <td><span className="skeleton-line wide" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line wide" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line" /></td>
    </tr>
  ))
}

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatCurrency(value) {
  return currency.format(Number(value || 0)).replace(/\s/g, ' ')
}

function renderTags(tags) {
  const list = Array.isArray(tags) ? tags : []
  if (list.length === 0) return <span>-</span>
  return <span>{list.slice(0, 3).join(', ')}{list.length > 3 ? '…' : ''}</span>
}

export default function FinanceTable({ rows, loading, onEdit, onDelete }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Date</th>
            <th>Type</th>
            <th>Amount</th>
            <th>Description</th>
            <th>Tags</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {loading ? (
            <FinanceSkeletonRows />
          ) : rows.length === 0 ? (
            <tr>
              <td className="empty-cell" colSpan="6">
                <strong>No transactions yet</strong>
                <span>Add revenue and expenses to generate your profit chart.</span>
              </td>
            </tr>
          ) : rows.map((row) => (
            <tr key={row.id}>
              <td>
                <strong>{new Date(row.occurred_at).toLocaleDateString('id-ID')}</strong>
                <span>{new Date(row.created_at).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })}</span>
              </td>
              <td><StatusPill value={row.tx_type} /></td>
              <td>
                <strong>{formatCurrency(row.amount_idr)}</strong>
                <span>{row.tx_type === 'expense' ? 'Outflow' : 'Inflow'}</span>
              </td>
              <td>
                <strong>{row.description}</strong>
                <span>ID {row.id}</span>
              </td>
              <td>{renderTags(row.tags)}</td>
              <td>
                <div className="action-row">
                  <button className="ghost-button" type="button" onClick={() => onEdit(row)}>Edit</button>
                  <button className="danger-button" type="button" onClick={() => onDelete(row)}>Delete</button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

