function StatusPill({ value }) {
  return <span className={`status-pill status-${String(value || '').replace(' ', '-')}`}>{value}</span>
}

function ProcurementSkeletonRows() {
  return Array.from({ length: 6 }, (_, index) => (
    <tr key={index}>
      <td><span className="skeleton-line wide" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line short" /></td>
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

export default function ProcurementTable({ requests, loading, onEdit, onDelete }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Request</th>
            <th>Vendor</th>
            <th>Amount</th>
            <th>Priority</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {loading ? (
            <ProcurementSkeletonRows />
          ) : requests.length === 0 ? (
            <tr>
              <td className="empty-cell" colSpan="6">
                <strong>No procurement requests yet</strong>
                <span>Create your first request and manage approvals from Supabase.</span>
              </td>
            </tr>
          ) : requests.map((request) => (
            <tr key={request.id}>
              <td>
                <strong>{request.item_description}</strong>
                <span>{request.request_code} • {request.category || 'General'}</span>
              </td>
              <td>
                <strong>{request.vendor}</strong>
                <span>{request.requester || '—'}</span>
              </td>
              <td>
                <strong>{formatCurrency(request.amount_idr)}</strong>
                <span>{new Date(request.requested_at).toLocaleDateString('id-ID')}</span>
              </td>
              <td><StatusPill value={request.priority} /></td>
              <td><StatusPill value={request.status} /></td>
              <td>
                <div className="action-row">
                  <button className="ghost-button" type="button" onClick={() => onEdit(request)}>Edit</button>
                  <button className="danger-button" type="button" onClick={() => onDelete(request)}>Delete</button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

