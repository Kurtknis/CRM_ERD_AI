export default function DeleteInventoryModal({ item, isOpen, onClose, onConfirm, deleting }) {
  if (!isOpen || !item) return null

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section className="modal-card confirm-modal" onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow danger">Delete inventory item</p>
            <h2>Remove {item.item_name}?</h2>
            <span>This action removes the SKU from Supabase.</span>
          </div>
          <button type="button" className="icon-button" onClick={onClose} disabled={deleting} aria-label="Close modal">x</button>
        </div>

        <div className="delete-summary">
          <strong>{item.sku}</strong>
          <span>{item.category} • {item.unit}</span>
        </div>

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose} disabled={deleting}>Cancel</button>
          <button type="button" className="danger-button" onClick={onConfirm} disabled={deleting}>
            {deleting ? 'Deleting...' : 'Delete Item'}
          </button>
        </div>
      </section>
    </div>
  )
}

