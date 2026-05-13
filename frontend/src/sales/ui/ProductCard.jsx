import { motion } from 'framer-motion'
import InventoryAlertBadge from './InventoryAlertBadge.jsx'
import { formatIDR } from '../../utils/currency.js'

export default function ProductCard({ product, onQuickSell }) {
  return (
    <motion.div
      whileHover={{ y: -2 }}
      transition={{ duration: 0.15 }}
      className="panel glass-card"
    >
      <div className="panel-heading">
        <div>
          <h2 style={{ fontSize: 16, margin: 0 }}>{product.product_name}</h2>
          <p style={{ margin: '6px 0 0' }}>{product.category || '—'} • {formatIDR(product.price)}</p>
        </div>
        <InventoryAlertBadge stock={product.stock} />
      </div>

      <div className="action-row" style={{ marginTop: 14 }}>
        <button
          type="button"
          className="primary-button"
          onClick={() => onQuickSell?.(product)}
          disabled={Number(product.stock || 0) <= 0}
        >
          Quick Sale
        </button>
      </div>
    </motion.div>
  )
}

