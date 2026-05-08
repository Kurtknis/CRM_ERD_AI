import { motion } from 'framer-motion'

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatCurrency(value) {
  return currency.format(Number(value || 0)).replace(/\s/g, ' ')
}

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
      <strong>{formatCurrency(value)}</strong>
      <small>{hint}</small>
    </motion.button>
  )
}

