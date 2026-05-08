function StatusPill({ value }) {
  return <span className={`status-pill status-${String(value || '').replace(' ', '-')}`}>{value}</span>
}

function InventorySkeletonRows() {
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

export default function InventoryTable({ items, loading, onEdit, onDelete }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Item</th>
            <th>Stock</th>
            <th>Min / Max</th>
            <th>Status</th>
            <th>Location</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {loading ? (
            <InventorySkeletonRows />
          ) : items.length === 0 ? (
            <tr>
              <td className="empty-cell" colSpan="6">
                <strong>No inventory items yet</strong>
                <span>Start by inserting your first SKU to Supabase.</span>
              </td>
            </tr>
          ) : items.map((item) => (
            <tr key={item.id}>
              <td>
                <strong>{item.item_name}</strong>
                <span>{item.category} • {item.sku}</span>
              </td>
              <td>
                <strong>{item.stock} {item.unit}</strong>
                <span>Updated {new Date(item.last_updated_at || item.created_at).toLocaleString('id-ID')}</span>
              </td>
              <td>{item.min_stock} / {item.max_stock} {item.unit}</td>
              <td><StatusPill value={item.status || '-'} /></td>
              <td>{item.location || '-'}</td>
              <td>
                <div className="action-row">
                  <button className="ghost-button" type="button" onClick={() => onEdit(item)}>Edit</button>
                  <button className="danger-button" type="button" onClick={() => onDelete(item)}>Delete</button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

