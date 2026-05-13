import { motion } from 'framer-motion'
import { formatIDR } from '../../utils/currency.js'

export default function FinanceMetricCard({ label, value, hint, tone = 'green', kind = 'currency' }) {
  const displayValue = kind === 'currency' ? formatIDR(value) : String(value ?? 0)

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: 'easeOut' }}
      className={`kpi-card tone-${tone} revenue-glow revenue-glow-${tone}`}
    >
      <span>{label}</span>
      <strong>{displayValue}</strong>
      <small>{hint}</small>
    </motion.div>
  )
}

