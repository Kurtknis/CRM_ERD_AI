import { useMemo, useState } from 'react'
import FormField from '../ui/FormField.jsx'

const blankItem = {
  sku: '',
  item_name: '',
  category: '',
  unit: 'pcs',
  stock: 0,
  min_stock: 0,
  max_stock: 0,
  location: '',
}

function validate(values) {
  const errors = {}
  if (!values.sku?.trim()) errors.sku = 'SKU is required.'
  if (!values.item_name?.trim()) errors.item_name = 'Item name is required.'
  if (!values.category?.trim()) errors.category = 'Category is required.'

  const stock = Number(values.stock)
  const min = Number(values.min_stock)
  const max = Number(values.max_stock)

  if (!Number.isFinite(stock) || stock < 0) errors.stock = 'Stock must be 0 or greater.'
  if (!Number.isFinite(min) || min < 0) errors.min_stock = 'Min stock must be 0 or greater.'
  if (!Number.isFinite(max) || max < 0) errors.max_stock = 'Max stock must be 0 or greater.'
  if (Number.isFinite(min) && Number.isFinite(max) && max < min) errors.max_stock = 'Max stock must be >= min stock.'

  return errors
}

export default function InventoryModal({ mode, item, isOpen, onClose, onSubmit, saving }) {
  const initialValues = useMemo(() => item ? ({
    sku: item.sku || '',
    item_name: item.item_name || '',
    category: item.category || '',
    unit: item.unit || 'pcs',
    stock: Number(item.stock ?? 0),
    min_stock: Number(item.min_stock ?? 0),
    max_stock: Number(item.max_stock ?? 0),
    location: item.location || '',
  }) : blankItem, [item])

  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})

  const title = mode === 'edit' ? 'Edit Inventory Item' : 'Add Inventory Item'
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
            <p className="eyebrow">Inventory</p>
            <h2>{title}</h2>
            <span>Track SKUs, stock boundaries, and operational locations.</span>
          </div>
          <button type="button" className="icon-button" onClick={onClose} disabled={saving} aria-label="Close modal">x</button>
        </div>

        <div className="form-grid">
          <FormField label="SKU" name="sku" value={values.sku} onChange={handleChange} error={errors.sku} required placeholder="INV-1001" />
          <FormField label="Item Name" name="item_name" value={values.item_name} onChange={handleChange} error={errors.item_name} required placeholder="Cheddar Slices" />
          <FormField label="Category" name="category" value={values.category} onChange={handleChange} error={errors.category} required placeholder="Dairy" />
          <FormField label="Unit" name="unit" value={values.unit} onChange={handleChange} error={errors.unit} placeholder="pcs" />
          <FormField label="Stock" name="stock" type="number" value={values.stock} onChange={handleChange} error={errors.stock} placeholder="0" />
          <FormField label="Min Stock" name="min_stock" type="number" value={values.min_stock} onChange={handleChange} error={errors.min_stock} placeholder="0" />
          <FormField label="Max Stock" name="max_stock" type="number" value={values.max_stock} onChange={handleChange} error={errors.max_stock} placeholder="0" />
          <FormField label="Location" name="location" value={values.location} onChange={handleChange} error={errors.location} placeholder="Warehouse A" />
        </div>

        <div className="modal-actions">
          <button type="button" className="ghost-button" onClick={onClose} disabled={saving}>Cancel</button>
          <button type="submit" className="primary-button" disabled={saving || (mode === 'edit' && !isDirty)}>
            {saving ? 'Saving...' : mode === 'edit' ? 'Save Changes' : 'Create Item'}
          </button>
        </div>
      </form>
    </div>
  )
}

