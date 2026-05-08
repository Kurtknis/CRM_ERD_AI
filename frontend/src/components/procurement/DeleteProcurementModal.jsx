export default function DeleteProcurementModal({ request, isOpen, onClose, onConfirm, deleting }) {
  if (!isOpen || !request) return null

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section className="modal-card confirm-modal" onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow danger">Delete procurement request</p>
            <h2>Remove {request.request_code}?</h2>
            <span>This action removes the request from Supabase.</span>
          </div>
          <button type="button" className="icon-button" onClick={onClose} disabled={deleting} aria-label="Close modal">x</button>
        </div>

        <div className="delete-summary">
          <strong>{request.item_description}</strong>
          <span>{request.vendor} • {request.status}</span>
        </div>

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose} disabled={deleting}>Cancel</button>
          <button type="button" className="danger-button" onClick={onConfirm} disabled={deleting}>
            {deleting ? 'Deleting...' : 'Delete Request'}
          </button>
        </div>
      </section>
    </div>
  )
}

