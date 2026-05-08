import { useMemo, useState } from 'react'
import FormField from '../ui/FormField.jsx'

const blankRequest = {
  request_code: '',
  item_description: '',
  category: '',
  vendor: '',
  requester: '',
  amount_idr: 0,
  priority: 'medium',
  status: 'pending',
  requested_at: new Date().toISOString().slice(0, 10),
}

function validate(values) {
  const errors = {}
  if (!values.request_code?.trim()) errors.request_code = 'Request code is required.'
  if (!values.item_description?.trim()) errors.item_description = 'Description is required.'
  if (!values.vendor?.trim()) errors.vendor = 'Vendor is required.'

  const amount = Number(values.amount_idr)
  if (!Number.isFinite(amount) || amount < 0) errors.amount_idr = 'Amount must be 0 or greater.'

  if (!values.requested_at) errors.requested_at = 'Date is required.'
  return errors
}

export default function ProcurementModal({ mode, request, isOpen, onClose, onSubmit, saving }) {
  const initialValues = useMemo(() => request ? ({
    request_code: request.request_code || '',
    item_description: request.item_description || '',
    category: request.category || '',
    vendor: request.vendor || '',
    requester: request.requester || '',
    amount_idr: Number(request.amount_idr ?? 0),
    priority: request.priority || 'medium',
    status: request.status || 'pending',
    requested_at: request.requested_at || new Date().toISOString().slice(0, 10),
  }) : blankRequest, [request])

  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})

  const title = mode === 'edit' ? 'Edit Procurement Request' : 'New Procurement Request'
  const isDirty = useMemo(() => JSON.stringify(values) !== JSON.stringify(initialValues), [initialValues, values])

  if (!isOpen) return null

  function handleChange(event) {
    const { name, value } = event.target
    setValues((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: '' }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const nextErrors = validate(values)
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors)
      return
    }
    await onSubmit(values)
  }

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <form className="modal-card employee-modal" onSubmit={handleSubmit} onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow">Procurement</p>
            <h2>{title}</h2>
            <span>Track approvals, vendors, and Rupiah exposure cleanly.</span>
          </div>
          <button type="button" className="icon-button" onClick={onClose} disabled={saving} aria-label="Close modal">x</button>
        </div>

        <div className="form-grid">
          <FormField label="Request Code" name="request_code" value={values.request_code} onChange={handleChange} error={errors.request_code} required placeholder="PR-0001" />
          <FormField label="Vendor" name="vendor" value={values.vendor} onChange={handleChange} error={errors.vendor} required placeholder="Dairy Nusantara" />
          <FormField label="Item / Description" name="item_description" value={values.item_description} onChange={handleChange} error={errors.item_description} required placeholder="Premium cheddar bulk (20kg)" />
          <FormField label="Category" name="category" value={values.category} onChange={handleChange} error={errors.category} placeholder="Kitchen" />
          <FormField label="Requester" name="requester" value={values.requester} onChange={handleChange} error={errors.requester} placeholder="Rina (Ops)" />
          <FormField label="Amount (IDR)" name="amount_idr" type="number" value={values.amount_idr} onChange={handleChange} error={errors.amount_idr} placeholder="0" />
          <FormField label="Priority" name="priority" error={errors.priority} required>
            <select className={errors.priority ? 'field field-error' : 'field'} name="priority" value={values.priority} onChange={handleChange}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </FormField>
          <FormField label="Status" name="status" error={errors.status} required>
            <select className={errors.status ? 'field field-error' : 'field'} name="status" value={values.status} onChange={handleChange}>
              <option value="pending">Pending</option>
              <option value="review">Review</option>
              <option value="approved">Approved</option>
              <option value="rejected">Rejected</option>
            </select>
          </FormField>
          <FormField label="Requested At" name="requested_at" type="date" value={values.requested_at} onChange={handleChange} error={errors.requested_at} required />
        </div>

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose} disabled={saving}>Cancel</button>
          <button type="submit" className="primary-button" disabled={saving || (mode === 'edit' && !isDirty)}>
            {saving ? 'Saving...' : mode === 'edit' ? 'Save Changes' : 'Create Request'}
          </button>
        </div>
      </form>
    </div>
  )
}

