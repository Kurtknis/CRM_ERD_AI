import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { financeService } from './services/financeService.js'
import { useToast } from './components/ui/toastContext.js'
import FinanceTable from './components/finance/FinanceTable.jsx'
import FinanceModal from './components/finance/FinanceModal.jsx'
import DeleteFinanceModal from './components/finance/DeleteFinanceModal.jsx'
import RevenueOverviewChart from './components/dashboard/RevenueOverviewChart.jsx'
import { useFinanceRealtime } from './finance/useFinanceRealtime.js'
import FinanceMetricCard from './finance/ui/FinanceMetricCard.jsx'
import LowStockAlert from './finance/ui/LowStockAlert.jsx'
import LiveActivityFeed from './finance/ui/LiveActivityFeed.jsx'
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

function monthKey(dateString) {
  const date = new Date(dateString)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  return `${year}-${month}`
}

function formatMonthLabel(key) {
  const [y, m] = key.split('-')
  const date = new Date(Number(y), Number(m) - 1, 1)
  return date.toLocaleDateString('id-ID', { month: 'short' })
}

const PROFIT_GOAL = 2_000_000

export default function FinanceView({ onActivity }) {
  const toast = useToast()
  const firstLoadRef = useRef(true)
  const financeRealtime = useFinanceRealtime()

  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const [query, setQuery] = useState('')
  const [typeFilter, setTypeFilter] = useState('all')

  const [modalMode, setModalMode] = useState('create')
  const [editingTx, setEditingTx] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [isModalOpen, setIsModalOpen] = useState(false)

  const loadRows = useCallback(async ({ quiet = false } = {}) => {
    if (firstLoadRef.current) {
      setLoading(true)
    } else if (!quiet) {
      setRefreshing(true)
    }

    try {
      const data = await financeService.list({ limit: 400 })
      setRows(data ?? [])
      firstLoadRef.current = false
      if (!quiet) onActivity?.(`Finance synced: ${data?.length ?? 0} transactions.`)
    } catch (error) {
      toast.error('Finance sync failed', getErrorMessage(error))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [onActivity, toast])

  useEffect(() => {
    queueMicrotask(() => loadRows({ quiet: true }))
  }, [loadRows])

  // Keep Profit/Cashflow in sync with Sales-generated finance entries.
  useEffect(() => {
    if (financeRealtime.loading) return
    void loadRows({ quiet: true })
  }, [financeRealtime.loading, loadRows])

  const filtered = useMemo(() => {
    const search = query.trim().toLowerCase()
    return rows.filter((row) => {
      const matchesSearch = !search || [
        row.description,
        row.tx_type,
        ...(Array.isArray(row.tags) ? row.tags : []),
      ].some((value) => String(value || '').toLowerCase().includes(search))

      const matchesType = typeFilter === 'all' || row.tx_type === typeFilter
      return matchesSearch && matchesType
    })
  }, [query, rows, typeFilter])

  const aggregates = useMemo(() => {
    const nowKey = monthKey(new Date().toISOString())
    const byMonth = new Map()

    for (const row of rows) {
      const key = monthKey(row.occurred_at || row.created_at)
      const bucket = byMonth.get(key) || { revenue: 0, expense: 0 }
      const amount = Number(row.amount_idr || 0)
      if (row.tx_type === 'expense') bucket.expense += amount
      else bucket.revenue += amount
      byMonth.set(key, bucket)
    }

    const keys = Array.from(byMonth.keys()).sort()
    const recent = keys.slice(-12)

    const series = recent.map((key) => {
      const bucket = byMonth.get(key) || { revenue: 0, expense: 0 }
      const profit = bucket.revenue - bucket.expense
      return { name: formatMonthLabel(key), value: profit }
    })

    const currentBucket = byMonth.get(nowKey) || { revenue: 0, expense: 0 }
    const monthProfit = currentBucket.revenue - currentBucket.expense
    const totalProfit = keys.reduce((sum, key) => {
      const b = byMonth.get(key)
      return sum + (b.revenue - b.expense)
    }, 0)

    return {
      monthRevenue: currentBucket.revenue,
      monthExpense: currentBucket.expense,
      monthProfit,
      totalProfit,
      series,
    }
  }, [rows])

  function openCreateModal() {
    setModalMode('create')
    setEditingTx(null)
    setIsModalOpen(true)
  }

  function openEditModal(tx) {
    setModalMode('edit')
    setEditingTx(tx)
    setIsModalOpen(true)
  }

  function closeModal() {
    if (saving) return
    setIsModalOpen(false)
    setEditingTx(null)
  }

  async function handleCreate(values) {
    if (saving) return
    setSaving(true)
    try {
      const created = await financeService.create(values)
      setRows((current) => [created, ...current])
      setIsModalOpen(false)
      toast.success('Transaction created', `${created.tx_type} saved.`)
      onActivity?.(`Created finance entry ${created.tx_type} Rp ${created.amount_idr}.`)
    } catch (error) {
      toast.error('Create failed', getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function handleUpdate(values) {
    if (saving || !editingTx) return
    const previous = rows
    const optimistic = { ...editingTx, ...values }
    setSaving(true)
    setRows((current) => current.map((r) => (r.id === editingTx.id ? optimistic : r)))
    try {
      const updated = await financeService.update(editingTx.id, values)
      setRows((current) => current.map((r) => (r.id === editingTx.id ? updated : r)))
      setIsModalOpen(false)
      setEditingTx(null)
      toast.success('Transaction updated', 'Saved successfully.')
      onActivity?.(`Updated finance entry ${updated.id}.`)
    } catch (error) {
      setRows(previous)
      toast.error('Update failed', getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function handleSubmit(values) {
    if (modalMode === 'edit') return await handleUpdate(values)
    return await handleCreate(values)
  }

  async function handleDelete() {
    if (deleting || !deleteTarget) return
    const target = deleteTarget
    const previous = rows
    setDeleting(true)
    setDeleteTarget(null)
    setRows((current) => current.filter((r) => r.id !== target.id))
    try {
      await financeService.remove(target.id)
      toast.success('Transaction deleted', 'Entry removed.')
      onActivity?.(`Deleted finance entry ${target.id}.`)
    } catch (error) {
      setRows(previous)
      toast.error('Delete failed', getErrorMessage(error))
    } finally {
      setDeleting(false)
    }
  }

  const goalProgress = Math.max(0, Math.min(1, aggregates.monthProfit / PROFIT_GOAL))

  return (
    <>
      <header className="view-header">
        <div>
          <p className="eyebrow">Finance + Sales Sync</p>
          <h1>Realtime Finance Dashboard</h1>
          <p>Sales inserts automatically create revenue entries and update analytics instantly.</p>
        </div>
        <div className="header-actions">
          <button className="ghost-button" onClick={() => financeRealtime.refresh()} disabled={financeRealtime.refreshing || financeRealtime.loading}>
            {financeRealtime.refreshing ? 'Syncing...' : 'Sync'}
          </button>
          <button className="primary-button" onClick={openCreateModal}>Add Transaction</button>
        </div>
      </header>

      <section className="kpi-grid employee-kpis">
        <FinanceMetricCard
          label="Total Revenue"
          value={financeRealtime.kpis.totalRevenue}
          hint={`${financeRealtime.kpis.totalTransactions} transactions`}
          tone="green"
        />
        <FinanceMetricCard
          label="Today Revenue"
          value={financeRealtime.kpis.todayRevenue}
          hint={`${financeRealtime.kpis.todayTransactions} transactions today`}
          tone="blue"
        />
        <FinanceMetricCard
          label="Revenue Growth"
          value={Math.abs(financeRealtime.kpis.revenueGrowthPct).toFixed(1)}
          hint={`${financeRealtime.kpis.revenueGrowthPct >= 0 ? '+' : '-'}${Math.abs(financeRealtime.kpis.revenueGrowthPct).toFixed(1)}% vs yesterday`}
          tone={financeRealtime.kpis.revenueGrowthPct >= 0 ? 'green' : 'red'}
          kind="text"
        />
        <FinanceMetricCard
          label="Low Stock Alerts"
          value={financeRealtime.lowStock.length}
          hint={financeRealtime.lowStock.length ? 'Action needed' : 'All healthy'}
          tone={financeRealtime.lowStock.length ? 'red' : 'amber'}
          kind="text"
        />
      </section>

      <section className="dashboard-grid" style={{ marginTop: 18 }}>
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Recent Sales</h2>
              <p>Live transaction table synchronized with Sales input.</p>
            </div>
          </div>
          <div style={{ marginTop: 14 }}>
            <RecentTransactionTable transactions={financeRealtime.recentSales} loading={financeRealtime.loading} />
          </div>
        </article>

        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Low Stock Alerts</h2>
              <p>Auto-updates when sales reduce inventory.</p>
            </div>
          </div>
          <div style={{ marginTop: 14 }}>
            <LowStockAlert products={financeRealtime.lowStock} loading={financeRealtime.loading} />
          </div>
        </article>
      </section>

      <section className="dashboard-grid" style={{ marginTop: 18 }}>
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Top Products Today</h2>
              <p>Best selling products by revenue.</p>
            </div>
          </div>
          <ul className="activity-list" style={{ marginTop: 14 }}>
            {financeRealtime.loading ? (
              Array.from({ length: 5 }).map((_, idx) => (
                <li key={idx}><span className="skeleton-line wide" /></li>
              ))
            ) : financeRealtime.kpis.topProductsToday.length === 0 ? (
              <li>No sales today yet.</li>
            ) : financeRealtime.kpis.topProductsToday.map((row) => (
              <li key={row.product_id}>
                <strong>{row.product_name}</strong>
                <span>Qty {row.quantity} • Rp {Number(row.revenue || 0).toLocaleString('id-ID')}</span>
              </li>
            ))}
          </ul>
        </article>

        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Live Activity Feed</h2>
              <p>Realtime inserts from Sales.</p>
            </div>
          </div>
          <div style={{ marginTop: 14 }}>
            <LiveActivityFeed rows={financeRealtime.recentSales} loading={financeRealtime.loading} />
          </div>
        </article>
      </section>

      <section className="kpi-grid employee-kpis" style={{ marginTop: 18 }}>
        <FinanceMetricCard
          label="This Month Revenue (Profit Model)"
          value={aggregates.monthRevenue}
          hint="Includes sales-synced revenue + manual entries"
          tone="green"
        />
        <FinanceMetricCard
          label="This Month Expense"
          value={aggregates.monthExpense}
          hint="Outflow"
          tone="red"
        />
        <FinanceMetricCard
          label="This Month Profit"
          value={aggregates.monthProfit}
          hint={`Goal ${Math.round(goalProgress * 100)}%`}
          tone="blue"
        />
        <FinanceMetricCard
          label="Total Profit"
          value={aggregates.totalProfit}
          hint="All time"
          tone="amber"
        />
      </section>

      <section className="dashboard-grid">
        <RevenueOverviewChart
          title="Profit Trend"
          subtitle="Net profit per month (Revenue - Expense)"
          description="Click a month point to see profit reading. This chart becomes realistic as you input daily revenue and costs."
          data={aggregates.series.length ? aggregates.series : [{ name: '—', value: 0 }]}
          onPointSelect={(point) => onActivity?.(`Profit selected: ${point?.name || '-'} = ${formatCurrency(point?.value || 0)}.`)}
        />

        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Goal Tracker</h2>
              <p>Start profit goal: {formatCurrency(PROFIT_GOAL)} / month</p>
            </div>
          </div>
          <div style={{ marginTop: 18 }}>
            <div className="progress-bar">
              <div className="progress-bar__fill" style={{ width: `${Math.round(goalProgress * 100)}%` }} />
            </div>
            <p className="message" style={{ marginTop: 10 }}>
              Current month profit: <strong>{formatCurrency(aggregates.monthProfit)}</strong>. Remaining: <strong>{formatCurrency(Math.max(0, PROFIT_GOAL - aggregates.monthProfit))}</strong>.
            </p>
          </div>
        </article>
      </section>

      <section className="panel employee-panel" style={{ marginTop: 18 }}>
        <div className="toolbar employee-toolbar">
          <input
            className="field"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search description, tags..."
          />

          <div className="segmented">
            {['all', 'revenue', 'expense'].map((option) => (
              <button
                key={option}
                className={typeFilter === option ? 'active' : ''}
                onClick={() => setTypeFilter(option)}
              >
                {option}
              </button>
            ))}
          </div>

          <button className="ghost-button" onClick={() => { setQuery(''); setTypeFilter('all') }}>
            Reset
          </button>
        </div>

        <FinanceTable
          rows={filtered}
          loading={loading}
          onEdit={openEditModal}
          onDelete={setDeleteTarget}
        />

        <div className="table-footer">
          <span>Showing {filtered.length} of {rows.length} entries</span>
          <span>{refreshing ? 'Refreshing data...' : 'Optimistic updates enabled'}</span>
        </div>
      </section>

      {isModalOpen && (
        <FinanceModal
          key={`${modalMode}-${editingTx?.id || 'new'}`}
          mode={modalMode}
          tx={editingTx}
          isOpen={isModalOpen}
          onClose={closeModal}
          onSubmit={handleSubmit}
          saving={saving}
        />
      )}

      {deleteTarget && (
        <DeleteFinanceModal
          tx={deleteTarget}
          isOpen={Boolean(deleteTarget)}
          onClose={() => !deleting && setDeleteTarget(null)}
          onConfirm={handleDelete}
          deleting={deleting}
        />
      )}
    </>
  )
}

