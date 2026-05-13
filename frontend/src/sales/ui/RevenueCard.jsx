import { motion } from 'framer-motion'
import { formatIDR } from '../../utils/currency.js'

export default function RevenueCard({ label, value, hint, tone = 'green', onClick }) {
  return (
    <motion.button
      type="button"
      whileHover={{ y: -2 }}
      whileTap={{ scale: 0.98 }}
      className={`kpi-card tone-${tone} revenue-glow revenue-glow-${tone}`}
      onClick={onClick}
    >
      <span>{label}</span>
      <strong>{formatIDR(value)}</strong>
      <small>{hint}</small>
    </motion.button>
  )
}

