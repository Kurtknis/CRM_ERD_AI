import { useMemo, useState } from 'react'
import FormField from '../ui/FormField.jsx'

const blankTx = {
  occurred_at: new Date().toISOString().slice(0, 10),
  tx_type: 'revenue',
  description: '',
  amount_idr: 0,
  tags: '',
}

function validate(values) {
  const errors = {}
  if (!values.occurred_at) errors.occurred_at = 'Date is required.'
  if (!values.tx_type?.trim()) errors.tx_type = 'Type is required.'
  if (!values.description?.trim()) errors.description = 'Description is required.'

  const amount = Number(values.amount_idr)
  if (!Number.isFinite(amount) || amount < 0) errors.amount_idr = 'Amount must be 0 or greater.'

  return errors
}

export default function FinanceModal({ mode, tx, isOpen, onClose, onSubmit, saving }) {
  const initialValues = useMemo(() => tx ? ({
    occurred_at: tx.occurred_at || new Date().toISOString().slice(0, 10),
    tx_type: tx.tx_type || 'revenue',
    description: tx.description || '',
    amount_idr: Number(tx.amount_idr ?? 0),
    tags: Array.isArray(tx.tags) ? tx.tags.join(', ') : '',
  }) : blankTx, [tx])

  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})

  const title = mode === 'edit' ? 'Edit Transaction' : 'Add Transaction'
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
            <p className="eyebrow">Finance</p>
            <h2>{title}</h2>
            <span>Start from zero. Your chart updates from Supabase instantly.</span>
          </div>
          <button type="button" className="icon-button" onClick={onClose} disabled={saving} aria-label="Close modal">x</button>
        </div>

        <div className="form-grid">
          <FormField label="Occurred At" name="occurred_at" type="date" value={values.occurred_at} onChange={handleChange} error={errors.occurred_at} required />
          <FormField label="Type" name="tx_type" error={errors.tx_type} required>
            <select className={errors.tx_type ? 'field field-error' : 'field'} name="tx_type" value={values.tx_type} onChange={handleChange}>
              <option value="revenue">Revenue</option>
              <option value="expense">Expense</option>
            </select>
          </FormField>
          <FormField label="Amount (IDR)" name="amount_idr" type="number" value={values.amount_idr} onChange={handleChange} error={errors.amount_idr} required placeholder="0" />
          <FormField label="Description" name="description" value={values.description} onChange={handleChange} error={errors.description} required placeholder="Daily sales (GrabFood)" />
          <FormField label="Tags (comma separated)" name="tags" value={values.tags} onChange={handleChange} error={errors.tags} placeholder="sales, grabfood, outlet-a" />
        </div>

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose} disabled={saving}>Cancel</button>
          <button type="submit" className="primary-button" disabled={saving || (mode === 'edit' && !isDirty)}>
            {saving ? 'Saving...' : mode === 'edit' ? 'Save Changes' : 'Create Transaction'}
          </button>
        </div>
      </form>
    </div>
  )
}

