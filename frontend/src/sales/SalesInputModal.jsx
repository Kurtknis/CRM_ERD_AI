import { useEffect, useMemo, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import FormField from '../components/ui/FormField.jsx'

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatCurrency(value) {
  return currency.format(Number(value || 0)).replace(/\s/g, ' ')
}

export default function SalesInputModal({
  isOpen,
  onClose,
  products,
  onSubmit,
  defaultProductId,
  submitting = false,
}) {
  const firstProductId = products[0]?.id ?? null
  const [productId, setProductId] = useState(defaultProductId ?? firstProductId)
  const [quantity, setQuantity] = useState(1)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!isOpen) return
    setProductId(defaultProductId ?? firstProductId)
    setQuantity(1)
    setError('')
  }, [defaultProductId, firstProductId, isOpen])

  const selected = useMemo(() => products.find((p) => p.id === Number(productId)) || null, [productId, products])
  const unitPrice = Number(selected?.price || 0)
  const subtotal = unitPrice * Number(quantity || 0)
  const maxQty = Number(selected?.stock ?? 0)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    if (!selected) {
      setError('Select a product first.')
      return
    }

    const qty = Number(quantity)
    if (!Number.isFinite(qty) || qty <= 0) {
      setError('Quantity must be > 0.')
      return
    }

    if (qty > maxQty) {
      setError(`Not enough stock. Available: ${maxQty}.`)
      return
    }

    await onSubmit?.({ product_id: selected.id, quantity: qty })
  }

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          className="modal-backdrop"
          role="presentation"
          onMouseDown={() => !submitting && onClose?.()}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
        >
          <motion.form
            className="modal-card employee-modal sales-modal"
            onSubmit={handleSubmit}
            onMouseDown={(event) => event.stopPropagation()}
            initial={{ opacity: 0, y: 16, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 16, scale: 0.98 }}
            transition={{ duration: 0.18, ease: 'easeOut' }}
          >
            <div className="modal-header">
              <div>
                <p className="eyebrow">POS Input</p>
                <h2>New Sale Transaction</h2>
                <span>Pick a product, enter quantity, submit. Totals auto-calc.</span>
              </div>
              <button type="button" className="icon-button" onClick={onClose} disabled={submitting} aria-label="Close modal">x</button>
            </div>

            <div className="form-grid">
              <FormField label="Product" name="product_id" required>
                <select
                  className="field"
                  name="product_id"
                  value={productId ?? ''}
                  onChange={(event) => setProductId(event.target.value)}
                >
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.product_name} — {formatCurrency(p.price)} (stock {p.stock})
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField
                label="Quantity"
                name="quantity"
                type="number"
                required
                value={quantity}
                onChange={(event) => setQuantity(event.target.value)}
                placeholder="1"
              />

              <div className="panel glass-card" style={{ gridColumn: '1 / -1', padding: 14 }}>
                <div className="panel-heading">
                  <div>
                    <h2 style={{ margin: 0, fontSize: 14 }}>Auto subtotal</h2>
                    <p style={{ margin: '6px 0 0' }}>
                      Unit price: <strong>{formatCurrency(unitPrice)}</strong> • Available: <strong>{maxQty}</strong>
                    </p>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <p className="eyebrow" style={{ margin: 0 }}>Subtotal</p>
                    <h2 style={{ margin: 0 }}>{formatCurrency(subtotal)}</h2>
                  </div>
                </div>
                {error && <p className="message" style={{ marginTop: 10, color: 'rgba(248, 113, 113, 0.95)' }}>{error}</p>}
              </div>
            </div>

            <div className="modal-actions">
              <button type="button" className="ghost-button" onClick={onClose} disabled={submitting}>Cancel</button>
              <button type="submit" className="primary-button" disabled={submitting || !selected}>
                {submitting ? 'Submitting...' : 'Submit Transaction'}
              </button>
            </div>
          </motion.form>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

