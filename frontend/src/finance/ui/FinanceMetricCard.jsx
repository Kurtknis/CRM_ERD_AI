import { motion } from 'framer-motion'

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatCurrency(value) {
  return currency.format(Number(value || 0)).replace(/\s/g, ' ')
}

export default function FinanceMetricCard({ label, value, hint, tone = 'green', kind = 'currency' }) {
  const displayValue = kind === 'currency' ? formatCurrency(value) : String(value ?? 0)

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

