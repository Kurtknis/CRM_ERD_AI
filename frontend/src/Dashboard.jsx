import { useCallback, useEffect, useState } from 'react'
import Employees from './Employee.jsx'
import InventoryView from './InventoryView.jsx'
import ProcurementView from './ProcurementView.jsx'
import FinanceView from './FinanceView.jsx'
import SalesView from './SalesView.jsx'
import { supabase, supabaseConfigError } from './supabaseClient'
import RevenueOverviewChart from './components/dashboard/RevenueOverviewChart.jsx'

const currency = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

const navItems = ['Dashboard', 'Sales', 'Finance', 'Employees', 'Inventory', 'Procurement', 'Supabase']
const revenueSeries = [
  { name: 'Jan', value: 160000000 },
  { name: 'Feb', value: 185000000 },
  { name: 'Mar', value: 210000000 },
  { name: 'Apr', value: 198000000 },
  { name: 'May', value: 230000000 },
  { name: 'Jun', value: 256000000 },
  { name: 'Jul', value: 244000000 },
  { name: 'Aug', value: 271000000 },
  { name: 'Sep', value: 286000000 },
  { name: 'Oct', value: 258000000 },
  { name: 'Nov', value: 276000000 },
  { name: 'Dec', value: 272000000 },
]

function formatCurrency(value) {
  return currency.format(value).replace(/\s/g, ' ')
}

function ViewHeader({ eyebrow, title, description, action }) {
  return (
    <header className="view-header">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </header>
  )
}

function DataTable({ columns, rows, emptyText }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>{columns.map((column) => <th key={column.key}>{column.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td className="empty-cell" colSpan={columns.length}>{emptyText}</td>
            </tr>
          ) : rows.map((row) => (
            <tr key={row.id}>
              {columns.map((column) => (
                <td key={`${row.id}-${column.key}`}>
                  {column.render ? column.render(row[column.key], row) : row[column.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function Dashboard() {
  const [activeView, setActiveView] = useState('Dashboard')
  const [notice, setNotice] = useState('Ready.')
  const [activities, setActivities] = useState([
    'Rina approved PR-2050 for Paperline',
    'Stock alert created for Cheddar Slices',
    'Ardi updated Beef Patties count',
    'New employee onboarding checklist opened',
  ])
  const [tableName, setTableName] = useState('')
  const [supabaseRows, setSupabaseRows] = useState([])
  const [message, setMessage] = useState(supabaseConfigError)
  const [loading, setLoading] = useState(false)

  const [summary, setSummary] = useState({
    monthProfit: 0,
    employees: 0,
    pendingProcurement: 0,
    stockAlerts: 0,
    profitSeries: revenueSeries,
  })

  const loadSummary = useCallback(async () => {
    if (!supabase) return

    const startOfMonth = new Date()
    startOfMonth.setDate(1)
    startOfMonth.setHours(0, 0, 0, 0)
    const startIso = startOfMonth.toISOString().slice(0, 10)

    const [
      employeesCount,
      procurementRows,
      inventoryRows,
      financeRows,
    ] = await Promise.all([
      supabase.from('employees').select('id', { count: 'exact', head: true }),
      supabase
        .from('procurement_requests')
        .select('amount_idr,status')
        .in('status', ['pending', 'review']),
      supabase.from('inventory_items').select('stock,min_stock'),
      supabase
        .from('finance_transactions')
        .select('occurred_at,tx_type,amount_idr')
        .gte('occurred_at', startIso),
    ])

    const pendingProcurement = (procurementRows.data ?? []).reduce((sum, row) => sum + Number(row.amount_idr || 0), 0)
    const stockAlerts = (inventoryRows.data ?? []).filter((row) => {
      const stock = Number(row.stock || 0)
      const min = Number(row.min_stock || 0)
      return stock <= min * 0.5 || stock < min
    }).length

    const monthProfit = (financeRows.data ?? []).reduce((sum, row) => {
      const amount = Number(row.amount_idr || 0)
      return sum + (row.tx_type === 'expense' ? -amount : amount)
    }, 0)

    setSummary((current) => ({
      ...current,
      monthProfit,
      employees: employeesCount.count ?? 0,
      pendingProcurement,
      stockAlerts,
    }))
  }, [])

  useEffect(() => {
    void loadSummary()
  }, [loadSummary])

  const kpis = [
    {
      label: 'Profit (This Month)',
      value: formatCurrency(summary.monthProfit),
      change: 'From finance transactions',
      tone: 'green',
      view: 'Finance',
    },
    {
      label: 'Employees',
      value: summary.employees.toString(),
      change: 'Supabase directory records',
      tone: 'blue',
      view: 'Employees',
    },
    {
      label: 'Pending Procurement',
      value: formatCurrency(summary.pendingProcurement),
      change: 'Pending + review requests',
      tone: 'amber',
      view: 'Procurement',
    },
    {
      label: 'Stock Alerts',
      value: summary.stockAlerts.toString(),
      change: 'Low and critical stock',
      tone: 'red',
      view: 'Inventory',
    },
  ]

  function pushActivity(text) {
    setActivities((current) => [text, ...current].slice(0, 6))
    setNotice(text)
  }

  function openKpi(item) {
    setActiveView(item.view)
    pushActivity(`${item.label} card opened ${item.view}.`)
  }

  function refreshDashboard() {
    pushActivity(`Dashboard refreshed at ${new Date().toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })}.`)
    void loadSummary()
  }

  async function loadSupabaseRows() {
    if (!supabase) {
      setMessage(supabaseConfigError)
      return
    }

    if (!tableName.trim()) {
      setMessage('Masukkan nama tabel Supabase dulu.')
      return
    }

    setLoading(true)
    setMessage('')

    const { data, error } = await supabase
      .from(tableName.trim())
      .select('*')
      .limit(5)

    if (error) {
      setMessage(error.message)
      setSupabaseRows([])
    } else {
      setSupabaseRows(data ?? [])
      setMessage(`Loaded ${data?.length ?? 0} row from ${tableName.trim()}.`)
    }

    setLoading(false)
  }

  async function seedDemoData() {
    if (!supabase) {
      setMessage(supabaseConfigError)
      return
    }

    setLoading(true)
    setMessage('')

    const today = new Date().toISOString().slice(0, 10)

    const demoEmployees = [
      { employee_code: 'BF-001', full_name: 'Rina Prasetyo', department: 'Operations', role: 'Operations Lead', status: 'active', email: 'rina@company.co.id', phone: '+62 812 1111 2222' },
      { employee_code: 'BF-002', full_name: 'Ardi Wijaya', department: 'Warehouse', role: 'Inventory Staff', status: 'active', email: 'ardi@company.co.id', phone: '+62 812 3333 4444' },
      { employee_code: 'BF-003', full_name: 'Maya Sari', department: 'Finance', role: 'Procurement Analyst', status: 'on leave', email: 'maya@company.co.id', phone: '+62 812 5555 6666' },
    ]

    const demoInventory = [
      { sku: 'INV-1001', item_name: 'Burger Buns', category: 'Bakery', unit: 'pcs', stock: 420, min_stock: 180, max_stock: 700, location: 'Warehouse A', last_updated_at: new Date().toISOString() },
      { sku: 'INV-1002', item_name: 'Beef Patties', category: 'Frozen', unit: 'pcs', stock: 96, min_stock: 120, max_stock: 300, location: 'Freezer 1', last_updated_at: new Date().toISOString() },
      { sku: 'INV-1003', item_name: 'Cheddar Slices', category: 'Dairy', unit: 'packs', stock: 38, min_stock: 80, max_stock: 220, location: 'Chiller 2', last_updated_at: new Date().toISOString() },
    ]

    const demoProcurement = [
      { request_code: 'PR-0001', item_description: 'Frozen fries restock', category: 'Kitchen', vendor: 'Golden Harvest', requester: 'Rina', amount_idr: 39200000, priority: 'high', status: 'pending', requested_at: today },
      { request_code: 'PR-0002', item_description: 'POS receipt rolls', category: 'Store', vendor: 'Paperline', requester: 'Dimas', amount_idr: 5120000, priority: 'low', status: 'approved', requested_at: today },
      { request_code: 'PR-0003', item_description: 'Kitchen gloves', category: 'Safety', vendor: 'SafeServe Co.', requester: 'Ardi', amount_idr: 10240000, priority: 'medium', status: 'review', requested_at: today },
    ]

    // This month's profit example: revenue 12M - expense 10M = 2M
    const demoFinance = [
      { occurred_at: today, tx_type: 'revenue', description: 'Daily sales (all channels)', amount_idr: 12000000, tags: ['sales', 'daily'] },
      { occurred_at: today, tx_type: 'expense', description: 'COGS + operating costs', amount_idr: 10000000, tags: ['cogs', 'ops'] },
    ]

    const results = await Promise.allSettled([
      supabase.from('employees').upsert(demoEmployees, { onConflict: 'employee_code' }),
      supabase.from('inventory_items').upsert(demoInventory, { onConflict: 'sku' }),
      supabase.from('procurement_requests').upsert(demoProcurement, { onConflict: 'request_code' }),
      supabase.from('finance_transactions').insert(demoFinance),
    ])

    const failed = results
      .map((result) => (result.status === 'rejected' ? result.reason : null))
      .filter(Boolean)

    if (failed.length > 0) {
      setMessage(`Seed failed: ${failed[0]?.message || 'Unknown error'}`)
    } else {
      setMessage('Demo data inserted. Open Finance / Inventory / Procurement / Employees to see realistic UI.')
      pushActivity('Demo data seeded to Supabase.')
      void loadSummary()
    }

    setLoading(false)
  }

  function renderDashboard() {
    return (
      <>
        <ViewHeader
          eyebrow="Operational summary"
          title="BurgerFighter Command Center"
          description="Dark, zero-based CRM. All inserts/edits/deletes go straight to Supabase."
          action={(
            <div className="header-actions">
              <button className="ghost-button" onClick={() => setActiveView('Sales')}>New Sale</button>
              <button className="primary-button" onClick={refreshDashboard}>Refresh</button>
            </div>
          )}
        />

        <section className="kpi-grid">
          {kpis.map((item) => (
            <button className={`kpi-card tone-${item.tone}`} key={item.label} onClick={() => openKpi(item)}>
              <span>{item.label}</span>
              <strong>{item.value}</strong>
              <small>{item.change}</small>
            </button>
          ))}
        </section>

        <section className="dashboard-grid">
          <RevenueOverviewChart
            title="Revenue Overview"
            subtitle="Default series until you input Finance"
            data={summary.profitSeries}
            onPointSelect={(point) => pushActivity(`${point.name} selected: ${formatCurrency(point.value)}.`)}
          />

          <article className="panel">
            <div className="panel-heading">
              <div>
                <h2>Live Activity</h2>
                <p>{notice}</p>
              </div>
            </div>
            <ul className="activity-list">
              {activities.map((activity) => <li key={activity}>{activity}</li>)}
            </ul>
          </article>
        </section>
      </>
    )
  }

  function renderEmployees() {
    return <Employees onActivity={pushActivity} />
  }

  function renderSales() {
    return <SalesView onActivity={pushActivity} />
  }

  function renderFinance() {
    return <FinanceView onActivity={pushActivity} />
  }

  function renderInventory() {
    return <InventoryView onActivity={pushActivity} />
  }

  function renderProcurement() {
    return <ProcurementView onActivity={pushActivity} />
  }

  function renderSupabase() {
    return (
      <>
        <ViewHeader
          eyebrow="Database"
          title="Supabase Check"
          description="Quick table check + optional demo seed for realistic mock UI."
        />
        <section className="panel supabase-panel">
          <div className="supabase-controls">
            <input
              value={tableName}
              onChange={(event) => setTableName(event.target.value)}
              placeholder="Table name, contoh: employees"
              className="field"
            />
            <button className="primary-button" onClick={loadSupabaseRows} disabled={loading}>
              {loading ? 'Loading...' : 'Load rows'}
            </button>
            <button className="ghost-button" onClick={seedDemoData} disabled={loading}>
              Seed demo data
            </button>
          </div>
          {message && <p className="message">{message}</p>}
          {supabaseRows.length > 0 && (
            <pre className="data-preview">{JSON.stringify(supabaseRows, null, 2)}</pre>
          )}
        </section>
      </>
    )
  }

  const views = {
    Dashboard: renderDashboard,
    Sales: renderSales,
    Finance: renderFinance,
    Employees: renderEmployees,
    Inventory: renderInventory,
    Procurement: renderProcurement,
    Supabase: renderSupabase,
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <button className="brand-mark" onClick={() => setActiveView('Dashboard')}>GrillOps</button>
        <nav>
          {navItems.map((item) => (
            <button
              key={item}
              className={`nav-item ${activeView === item ? 'active' : ''}`}
              onClick={() => setActiveView(item)}
            >
              {item}
            </button>
          ))}
        </nav>
      </aside>

      <section className="content">
        {views[activeView]()}
      </section>
    </main>
  )
}
