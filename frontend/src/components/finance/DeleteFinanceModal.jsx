export default function DeleteFinanceModal({ tx, isOpen, onClose, onConfirm, deleting }) {
  if (!isOpen || !tx) return null

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section className="modal-card confirm-modal" onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow danger">Delete transaction</p>
            <h2>Remove this entry?</h2>
            <span>This action deletes the transaction from Supabase.</span>
          </div>
          <button type="button" className="icon-button" onClick={onClose} disabled={deleting} aria-label="Close modal">x</button>
        </div>

        <div className="delete-summary">
          <strong>{tx.tx_type.toUpperCase()} • {new Date(tx.occurred_at).toLocaleDateString('id-ID')}</strong>
          <span>{tx.description}</span>
        </div>

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose} disabled={deleting}>Cancel</button>
          <button type="button" className="danger-button" onClick={onConfirm} disabled={deleting}>
            {deleting ? 'Deleting...' : 'Delete Transaction'}
          </button>
        </div>
      </section>
    </div>
  )
}

