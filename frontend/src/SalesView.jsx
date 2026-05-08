import { useMemo, useState } from 'react'
import { useToast } from './components/ui/toastContext.js'
import { salesService } from './services/salesService.js'
import { useSalesRealtime } from './sales/useSalesRealtime.js'
import SalesInputModal from './sales/SalesInputModal.jsx'
import RevenueCard from './sales/ui/RevenueCard.jsx'
import AnalyticsCard from './sales/ui/AnalyticsCard.jsx'
import ProductCard from './sales/ui/ProductCard.jsx'
import RecentTransactionTable from './sales/ui/RecentTransactionTable.jsx'

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

function formatCurrency(value) {
  return currency.format(Number(value || 0)).replace(/\s/g, ' ')
}

function getErrorMessage(error) {
  return error?.message || 'Something went wrong. Please try again.'
}

export default function SalesView({ onActivity }) {
  const toast = useToast()
  const { products, transactions, loading, refreshing, refresh, metrics } = useSalesRealtime({ recentLimit: 16 })

  const [isSaleModalOpen, setIsSaleModalOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [defaultProductId, setDefaultProductId] = useState(null)

  const topSellingText = useMemo(() => {
    if (metrics.topSelling.length === 0) return 'No sales yet.'
    return metrics.topSelling.map((row) => `${row.product_name} (${row.quantity})`).join(' • ')
  }, [metrics.topSelling])

  function openSaleModal(productId = null) {
    setDefaultProductId(productId)
    setIsSaleModalOpen(true)
  }

  async function submitSale({ product_id, quantity }) {
    if (submitting) return
    setSubmitting(true)
    try {
      const created = await salesService.create({ product_id, quantity })
      toast.success('Sale recorded', `${created.transaction_code} • ${formatCurrency(created.subtotal)}`)
      onActivity?.(`New sale ${created.transaction_code} (${quantity} item).`)
      setIsSaleModalOpen(false)
    } catch (error) {
      toast.error('Sale failed', getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <header className="view-header">
        <div>
          <p className="eyebrow">Real-time Sales</p>
          <h1>POS + Revenue Analytics</h1>
          <p>Cashier-fast input with automatic totals, live revenue KPIs, and stock reduction.</p>
        </div>
        <div className="header-actions">
          <button className="ghost-button" onClick={() => refresh()} disabled={refreshing || loading}>
            {refreshing ? 'Syncing...' : 'Sync'}
          </button>
          <button className="primary-button" onClick={() => openSaleModal()}>
            New Sale
          </button>
        </div>
      </header>

      <section className="kpi-grid">
        <RevenueCard
          label="Total Revenue (Recent)"
          value={metrics.totalRevenue}
          hint={`${metrics.totalTransactions} transactions in latest activity window`}
          tone="green"
        />
        <RevenueCard
          label="Today Revenue"
          value={metrics.todayRevenue}
          hint="Auto-updates from inserts"
          tone="blue"
        />
        <RevenueCard
          label="Top Selling"
          value={0}
          hint={topSellingText}
          tone="amber"
          onClick={() => onActivity?.('Top selling card opened.')}
        />
        <RevenueCard
          label="Low Stock Alerts"
          value={metrics.lowStock.length}
          hint={metrics.lowStock.length ? metrics.lowStock.map((p) => `${p.product_name} (${p.stock})`).join(', ') : 'No low stock items'}
          tone="red"
        />
      </section>

      <section className="dashboard-grid" style={{ marginTop: 18 }}>
        <AnalyticsCard
          title="Recent Sales Activity"
          subtitle="Live feed of transactions (auto-calculated subtotal)."
        >
          <RecentTransactionTable transactions={transactions} loading={loading} />
        </AnalyticsCard>

        <AnalyticsCard
          title="Low Stock Watchlist"
          subtitle="Products with stock ≤ 10. Auto-reduces on every sale."
        >
          <ul className="activity-list" style={{ marginTop: 0 }}>
            {metrics.lowStock.length === 0 ? (
              <li>All products are healthy. No alerts right now.</li>
            ) : metrics.lowStock.map((p) => (
              <li key={p.id}>
                <strong>{p.product_name}</strong>
                <span>{p.category || '—'} • remaining {p.stock}</span>
              </li>
            ))}
          </ul>
        </AnalyticsCard>
      </section>

      <section style={{ marginTop: 18 }}>
        <div className="panel-heading" style={{ marginBottom: 12 }}>
          <div>
            <h2>Products</h2>
            <p>Quick sale buttons for ultra-fast cashier workflow.</p>
          </div>
        </div>
        <div className="product-grid">
          {products.map((product) => (
            <ProductCard
              key={product.id}
              product={product}
              onQuickSell={(p) => openSaleModal(p.id)}
            />
          ))}
        </div>
      </section>

      <SalesInputModal
        isOpen={isSaleModalOpen}
        onClose={() => !submitting && setIsSaleModalOpen(false)}
        products={products}
        onSubmit={submitSale}
        defaultProductId={defaultProductId}
        submitting={submitting}
      />
    </>
  )
}

