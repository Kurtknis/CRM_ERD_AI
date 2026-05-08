import { motion } from 'framer-motion'

export default function AnalyticsCard({ title, subtitle, children }) {
  return (
    <motion.article
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22, ease: 'easeOut' }}
      className="panel"
    >
      <div className="panel-heading">
        <div>
          <h2>{title}</h2>
          <p>{subtitle}</p>
        </div>
      </div>
      <div style={{ marginTop: 14 }}>
        {children}
      </div>
    </motion.article>
  )
}

