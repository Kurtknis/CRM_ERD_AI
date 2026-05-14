import { useEffect, useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  analyticsAPI,
  dashboardAPI,
  financeAPI,
  inventoryAPI,
  salesAPI,
} from '../utils/api';
import { formatRupiah, formatIDRCompact as formatCompact } from '../utils/currency';

function EmptyState({ title, detail }) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white/50 p-6 text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-900/40 dark:text-slate-400">
      <p className="font-medium text-slate-700 dark:text-slate-200">{title}</p>
      <p className="mt-1">{detail}</p>
    </div>
  );
}

function MetricCard({ label, value, hint, tone = 'slate' }) {
  const tones = {
    slate: 'from-slate-900 to-slate-700 text-white',
    green: 'from-emerald-600 to-teal-500 text-white',
    amber: 'from-amber-500 to-orange-500 text-white',
    red: 'from-rose-600 to-red-500 text-white',
    blue: 'from-sky-600 to-indigo-600 text-white',
  };

  return (
    <article className={`min-h-[148px] rounded-2xl bg-gradient-to-br ${tones[tone]} p-6 shadow-sm ring-1 ring-black/5 transition hover:-translate-y-0.5 hover:shadow-md`}>
      <p className="text-sm font-medium opacity-80">{label}</p>
      <p className="mt-3 text-3xl font-semibold tracking-normal">{value}</p>
      <p className="mt-2 text-sm opacity-75">{hint}</p>
    </article>
  );
}

function Panel({ title, subtitle, children, action }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-950">
      <div className="mb-5 flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-slate-950 dark:text-white">{title}</h2>
          {subtitle && <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

function Skeleton() {
  return (
    <div className="space-y-6">
      <div className="h-24 animate-pulse rounded-3xl bg-slate-200 dark:bg-slate-800" />
      <div className="grid gap-4 md:grid-cols-4">
        {[1, 2, 3, 4].map((item) => (
          <div key={item} className="h-36 animate-pulse rounded-3xl bg-slate-200 dark:bg-slate-800" />
        ))}
      </div>
      <div className="h-80 animate-pulse rounded-3xl bg-slate-200 dark:bg-slate-800" />
    </div>
  );
}

export default function Dashboard() {
  const [state, setState] = useState({
    stats: null,
    lowStock: [],
    salesChart: [],
    topProducts: [],
    expenses: [],
    recentSales: [],
    intelligence: null,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadDashboard() {
    setLoading(true);
    setError('');
    try {
      const [
        statsRes,
        lowStockRes,
        salesChartRes,
        topProductsRes,
        expensesRes,
        recentSalesRes,
        intelligenceRes,
      ] = await Promise.all([
        dashboardAPI.getStats(),
        inventoryAPI.getLowStock(),
        analyticsAPI.getSalesChart({ days: 14 }),
        analyticsAPI.getTopProducts({ limit: 7 }),
        financeAPI.getExpensesByCategory(),
        salesAPI.getSales({ per_page: 8 }),
        analyticsAPI.getBusinessIntelligence({ range: 'month' }).catch(() => ({ data: null })),
      ]);

      setState({
        stats: statsRes.data || {},
        lowStock: Array.isArray(lowStockRes.data) ? lowStockRes.data : [],
        salesChart: Array.isArray(salesChartRes.data) ? salesChartRes.data : [],
        topProducts: Array.isArray(topProductsRes.data) ? topProductsRes.data : [],
        expenses: Array.isArray(expensesRes.data) ? expensesRes.data : [],
        recentSales: recentSalesRes.data?.sales || [],
        intelligence: intelligenceRes.data?.success ? intelligenceRes.data : null,
      });
    } catch (err) {
      setError(err?.response?.data?.error || err?.message || 'Unable to load dashboard data.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadDashboard();
  }, []);

  const stats = state.stats || {};
  const finance = stats.finance || {};
  const bi = state.intelligence || {};
  const biKpis = bi.kpis || {};
  const biInsights = bi.insights || [];
  const healthScore = useMemo(() => {
    const lowStockPenalty = Math.min((stats.inventory?.low_stock_count || 0) * 5, 35);
    const margin = Number(finance.total_revenue || 0) > 0
      ? (Number(finance.net_profit || 0) / Number(finance.total_revenue || 1)) * 100
      : 0;
    return Math.max(42, Math.min(98, Math.round(78 + margin / 3 - lowStockPenalty)));
  }, [finance, stats.inventory]);

  const salesChart = state.salesChart.map((row) => ({
    ...row,
    label: new Date(row.date).toLocaleDateString('id-ID', { day: '2-digit', month: 'short' }),
  }));

  if (loading) return <Skeleton />;

  return (
    <div className="min-h-screen space-y-6 bg-slate-50 text-slate-950 dark:bg-slate-950 dark:text-white">
      <header className="overflow-hidden rounded-3xl border border-slate-900 bg-slate-950 p-8 text-white shadow-sm dark:border-slate-800 dark:bg-white dark:text-slate-950">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-sm font-medium uppercase tracking-[0.18em] text-emerald-300 dark:text-emerald-600">BurgerPOS Command Center</p>
            <h1 className="mt-4 max-w-3xl text-4xl font-semibold tracking-normal md:text-5xl">
              Operational visibility for modern food businesses
            </h1>
            <p className="mt-4 max-w-2xl text-sm leading-6 text-slate-300 dark:text-slate-600">
              Monitor revenue, inventory, procurement, and financial performance in real time.
            </p>
          </div>
          <button
            onClick={loadDashboard}
            className="h-11 rounded-full bg-white px-5 text-sm font-semibold text-slate-950 transition hover:bg-slate-100 dark:bg-slate-950 dark:text-white"
          >
            Refresh
          </button>
        </div>
      </header>

      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-200">
          {error}
        </div>
      )}

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Today Revenue"
          value={formatCompact(stats.today?.revenue)}
          hint={`${stats.today?.transactions || 0} transactions today`}
          tone="green"
        />
        <MetricCard
          label="Monthly Revenue"
          value={formatCompact(stats.monthly?.revenue)}
          hint={`${stats.monthly?.transactions || 0} transactions this month`}
          tone="blue"
        />
        <MetricCard
          label="Net Profit"
          value={formatCompact(finance.net_profit)}
          hint={`Net margin ${Number(biKpis.net_profit_margin_percentage || 0).toFixed(1)}%`}
          tone={Number(finance.net_profit || 0) >= 0 ? 'slate' : 'red'}
        />
        <MetricCard
          label="Inventory Velocity"
          value={`${Number(biKpis.inventory_turnover_ratio || 0).toFixed(2)}x`}
          hint={`${Number(biKpis.daily_burn_rate || 0).toFixed(1)} units consumed per day`}
          tone={healthScore > 70 ? 'amber' : 'red'}
        />
      </section>

      {biInsights.length > 0 && (
        <section className="grid gap-4 lg:grid-cols-3">
          {biInsights.slice(0, 3).map((insight, index) => (
            <article key={`${insight.type}-${index}`} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-950">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Operational Insight</span>
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${
                  insight.severity === 'warning' || insight.severity === 'critical'
                    ? 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                    : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                }`}>
                  {insight.severity}
                </span>
              </div>
              <h2 className="text-base font-semibold text-slate-950 dark:text-white">{insight.title}</h2>
              <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">{insight.message}</p>
            </article>
          ))}
        </section>
      )}

      <section className="grid gap-6 xl:grid-cols-[1.45fr_0.9fr]">
        <Panel title="Revenue Overview" subtitle="Daily revenue trend from completed transactions">
          {salesChart.length ? (
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={salesChart}>
                  <defs>
                    <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fill: '#64748b', fontSize: 12 }} />
                  <YAxis tickFormatter={formatCompact} tick={{ fill: '#64748b', fontSize: 12 }} width={72} />
                  <Tooltip formatter={(value) => formatRupiah(value)} labelClassName="text-slate-950" />
                  <Area type="monotone" dataKey="revenue" stroke="#10b981" strokeWidth={3} fill="url(#revenueFill)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No sales trend yet" detail="Run the seeder to populate operational revenue data." />
          )}
        </Panel>

        <Panel title="Business Health" subtitle="Finance and inventory pressure at a glance">
          <div className="space-y-4">
            {[
              ['Total Revenue', finance.total_revenue],
              ['Total Expenses', finance.total_expenses],
              ['Gross Profit', finance.gross_profit],
              ['Net Profit', finance.net_profit],
            ].map(([label, value]) => (
              <div key={label} className="flex items-center justify-between rounded-2xl bg-slate-100 px-4 py-3 dark:bg-slate-900">
                <span className="text-sm text-slate-500 dark:text-slate-400">{label}</span>
                <strong className="text-sm text-slate-950 dark:text-white">{formatRupiah(value)}</strong>
              </div>
            ))}
          </div>
        </Panel>
      </section>

      <section className="grid gap-6 xl:grid-cols-3">
        <Panel title="Top Products" subtitle="Best sellers by quantity">
          {state.topProducts.length ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={state.topProducts} layout="vertical" margin={{ left: 20, right: 12 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
                  <XAxis type="number" hide />
                  <YAxis dataKey="name" type="category" width={126} tick={{ fill: '#64748b', fontSize: 12 }} />
                  <Tooltip formatter={(value, name) => [name === 'total_revenue' ? formatRupiah(value) : value, name]} />
                  <Bar dataKey="total_sold" radius={[0, 8, 8, 0]} fill="#0f172a" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No product ranking yet" detail="Sales will appear here after transactions are recorded." />
          )}
        </Panel>

        <Panel title="Inventory Alerts" subtitle="Items below operating threshold">
          <div className="space-y-3">
            {state.lowStock.length ? state.lowStock.slice(0, 6).map((product) => (
              <div key={product.id} className="rounded-2xl border border-rose-100 bg-rose-50 p-4 dark:border-rose-950 dark:bg-rose-950/30">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-medium text-slate-950 dark:text-white">{product.name}</p>
                  <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-rose-600 dark:bg-rose-950">
                    {product.stock_quantity} left
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Minimum stock {product.low_stock_threshold}</p>
              </div>
            )) : (
              <EmptyState title="Stock is healthy" detail="No item is currently below threshold." />
            )}
          </div>
        </Panel>

        <Panel title="Expense Breakdown" subtitle="Operating costs by category">
          {state.expenses.length ? (
            <div className="space-y-3">
              {state.expenses.slice(0, 7).map((row, index) => (
                <div key={row.category} className="flex items-center justify-between rounded-2xl bg-slate-100 p-3 dark:bg-slate-900">
                  <div className="flex items-center gap-3">
                    <span className="h-3 w-3 rounded-full" style={{ backgroundColor: ['#0f172a', '#10b981', '#f59e0b', '#ef4444', '#6366f1', '#14b8a6', '#64748b'][index % 7] }} />
                    <span className="text-sm capitalize text-slate-700 dark:text-slate-200">{row.category}</span>
                  </div>
                  <strong className="text-sm">{formatCompact(row.total)}</strong>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="No expenses yet" detail="Expense records will appear after finance entries are created." />
          )}
        </Panel>
      </section>

      <section className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <Panel title="Sales Analytics" subtitle="Transaction count across recent days">
          {salesChart.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={salesChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fill: '#64748b', fontSize: 12 }} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 12 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="count" stroke="#6366f1" strokeWidth={3} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No transaction count yet" detail="Seeded and live sales feed this chart." />
          )}
        </Panel>

        <Panel title="Recent Transactions" subtitle="Latest completed POS activity">
          <div className="overflow-hidden rounded-2xl border border-slate-200 dark:border-slate-800">
            {state.recentSales.length ? (
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-100 text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-900 dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Invoice</th>
                    <th className="px-4 py-3">Customer</th>
                    <th className="px-4 py-3">Method</th>
                    <th className="px-4 py-3 text-right">Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {state.recentSales.map((sale) => (
                    <tr key={sale.id} className="bg-white dark:bg-slate-950">
                      <td className="px-4 py-3 font-medium text-slate-950 dark:text-white">{sale.invoice_number}</td>
                      <td className="px-4 py-3 text-slate-500 dark:text-slate-400">{sale.customer_name || 'Walk-in'}</td>
                      <td className="px-4 py-3 capitalize text-slate-500 dark:text-slate-400">{sale.payment_method}</td>
                      <td className="px-4 py-3 text-right font-semibold">{formatRupiah(sale.grand_total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="p-4">
                <EmptyState title="No transactions yet" detail="Recent sales will appear here after checkout." />
              </div>
            )}
          </div>
        </Panel>
      </section>
    </div>
  );
}
