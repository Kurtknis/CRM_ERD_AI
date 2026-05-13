/**
 * Enterprise Analytics Dashboard
 * Production-grade business intelligence and reporting
 */

import { useState, useEffect, useMemo } from 'react';
import { analyticsAPI } from '../utils/api';
import { formatIDR, formatNumber } from '../utils/currency';
import { 
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, 
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  AreaChart, Area
} from 'recharts';
import toast from 'react-hot-toast';
import { 
  ArrowTrendingUpIcon, 
  ArrowTrendingDownIcon,
  ChartBarIcon,
  CurrencyDollarIcon,
  ShoppingCartIcon,
  UserGroupIcon,
  CubeIcon,
  TruckIcon,
  ArrowPathIcon,
  ExclamationTriangleIcon,
  ClockIcon
} from '@heroicons/react/24/outline';
import ChartCard from '../components/analytics/ChartCard';

const COLORS = ['#ef4444', '#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#14b8a6'];

const AnalyticsPage = () => {
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [dateRange, setDateRange] = useState('30d');
  
  // Analytics data states
  const [kpiSummary, setKpiSummary] = useState(null);
  const [topProducts, setTopProducts] = useState([]);
  const [categoryBreakdown, setCategoryBreakdown] = useState([]);
  const [hourlySales, setHourlySales] = useState([]);
  const [topCashiers, setTopCashiers] = useState([]);
  const [profitMargin, setProfitMargin] = useState([]);
  const [deadStock, setDeadStock] = useState([]);
  const [monthlyGrowth, setMonthlyGrowth] = useState([]);
  const [revenueVsExpenses, setRevenueVsExpenses] = useState([]);
  const [inventoryTurnover, setInventoryTurnover] = useState([]);
  const [procurementCosts, setProcurementCosts] = useState([]);

  useEffect(() => {
    fetchAllAnalytics();
  }, [dateRange]);

  const fetchAllAnalytics = async () => {
    setLoading(true);
    try {
      const [
        kpiRes,
        topProdRes,
        catRes,
        hourlyRes,
        cashiersRes,
        profitRes,
        deadStockRes,
        growthRes,
        revenueExpRes,
        turnoverRes,
        procurementRes
      ] = await Promise.all([
        analyticsAPI.getKPISummary().catch(() => ({ data: { success: false, data: {} } })),
        analyticsAPI.getTopProducts({ limit: 10 }).catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getCategoryBreakdown().catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getHourlySales().catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getTopCashiers({ limit: 5 }).catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getProfitMargin().catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getDeadStock({ days: 30 }).catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getMonthlyGrowth({ months: 6 }).catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getRevenueVsExpenses({ period: dateRange }).catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getInventoryTurnover().catch(() => ({ data: { success: false, data: [] } })),
        analyticsAPI.getProcurementCosts().catch(() => ({ data: { success: false, data: [] } }))
      ]);

      // Set KPI summary
      if (kpiRes.data?.success && kpiRes.data?.data) {
        setKpiSummary(kpiRes.data.data);
      }
      
      // Set other analytics data
      setTopProducts(topProdRes.data?.data || topProdRes.data || []);
      setCategoryBreakdown(catRes.data?.data || catRes.data || []);
      setHourlySales(hourlyRes.data?.data || hourlyRes.data || []);
      setTopCashiers(cashiersRes.data?.data || cashiersRes.data || []);
      setProfitMargin(profitRes.data?.data || profitRes.data || []);
      setDeadStock(deadStockRes.data?.data || deadStockRes.data || []);
      setMonthlyGrowth(growthRes.data?.data || growthRes.data || []);
      setRevenueVsExpenses(revenueExpRes.data?.data || revenueExpRes.data || []);
      setInventoryTurnover(turnoverRes.data?.data || turnoverRes.data || []);
      setProcurementCosts(procurementRes.data?.data || procurementRes.data || []);
    } catch (error) {
      console.error('Analytics fetch error:', error);
      toast.error('Failed to load some analytics');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleRefresh = () => {
    setRefreshing(true);
    fetchAllAnalytics();
  };

  // Memoized KPI calculations
  const kpis = useMemo(() => {
    if (!kpiSummary) {
      return {
        revenueToday: 0,
        revenueThisMonth: 0,
        grossProfit: 0,
        netProfit: 0,
        profitMargin: 0,
        inventoryValue: 0,
        averageOrderValue: 0,
        deadStockCount: 0
      };
    }

    return {
      revenueToday: kpiSummary.revenue_today || 0,
      revenueThisMonth: kpiSummary.revenue_this_month || 0,
      grossProfit: kpiSummary.gross_profit || 0,
      netProfit: kpiSummary.net_profit || 0,
      profitMargin: kpiSummary.profit_margin_percentage || 0,
      inventoryValue: kpiSummary.inventory_value || 0,
      averageOrderValue: kpiSummary.average_order_value || 0,
      deadStockCount: kpiSummary.dead_stock_count || 0
    };
  }, [kpiSummary]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-primary-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading analytics...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Enterprise Analytics
          </h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            Advanced business intelligence and insights
          </p>
        </div>
        
        <div className="flex items-center gap-3">
          {/* Date Range Selector */}
          <select
            value={dateRange}
            onChange={(e) => setDateRange(e.target.value)}
            className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500"
          >
            <option value="7d">Last 7 Days</option>
            <option value="30d">Last 30 Days</option>
            <option value="90d">Last 90 Days</option>
            <option value="1y">Last Year</option>
          </select>

          {/* Refresh Button */}
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            <ArrowPathIcon className={`w-5 h-5 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <KPICard
          title="Revenue Today"
          value={formatIDR(kpis.revenueToday)}
          icon={CurrencyDollarIcon}
          color="green"
          trend={monthlyGrowth.length > 0 ? monthlyGrowth[monthlyGrowth.length - 1]?.revenue_growth_pct : 0}
        />
        <KPICard
          title="Revenue This Month"
          value={formatIDR(kpis.revenueThisMonth)}
          icon={ArrowTrendingUpIcon}
          color="blue"
          trend={monthlyGrowth.length > 0 ? monthlyGrowth[monthlyGrowth.length - 1]?.revenue_growth_pct : 0}
        />
        <KPICard
          title="Gross Profit"
          value={formatIDR(kpis.grossProfit)}
          icon={ChartBarIcon}
          color="emerald"
        />
        <KPICard
          title="Net Profit"
          value={formatIDR(kpis.netProfit)}
          icon={ArrowTrendingUpIcon}
          color="purple"
        />
        <KPICard
          title="Profit Margin"
          value={`${kpis.profitMargin.toFixed(1)}%`}
          icon={ArrowTrendingUpIcon}
          color="indigo"
        />
        <KPICard
          title="Inventory Value"
          value={formatIDR(kpis.inventoryValue)}
          icon={CubeIcon}
          color="orange"
        />
        <KPICard
          title="Avg Order Value"
          value={formatIDR(kpis.averageOrderValue)}
          icon={ShoppingCartIcon}
          color="teal"
        />
        <KPICard
          title="Dead Stock Count"
          value={formatNumber(kpis.deadStockCount)}
          icon={ExclamationTriangleIcon}
          color="red"
        />
      </div>

      {/* Advanced Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Hourly Sales Heatmap */}
        <ChartCard title="Hourly Sales Pattern" icon={ClockIcon} loading={loading}>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={hourlySales}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="hour" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip 
                contentStyle={{ backgroundColor: '#1F2937', border: 'none', borderRadius: '8px' }}
                formatter={(value) => [formatIDR(value), 'Revenue']}
              />
              <Area type="monotone" dataKey="total_revenue" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Weekly Sales Trend */}
        <ChartCard title="Weekly Sales Trend" icon={ArrowTrendingUpIcon} loading={loading}>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={revenueVsExpenses.slice(-7)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="period" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip 
                contentStyle={{ backgroundColor: '#1F2937', border: 'none', borderRadius: '8px' }}
                formatter={(value) => [formatIDR(value), 'Revenue']}
              />
              <Line type="monotone" dataKey="revenue" stroke="#10b981" strokeWidth={3} dot={{ fill: '#10b981' }} />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Monthly Growth Chart */}
        <ChartCard title="Monthly Growth Chart" icon={ArrowTrendingUpIcon} loading={loading}>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={monthlyGrowth}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="month_key" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip 
                contentStyle={{ backgroundColor: '#1F2937', border: 'none', borderRadius: '8px' }}
                formatter={(value) => [`${value}%`, 'Growth']}
              />
              <Bar dataKey="revenue_growth_pct" fill="#10b981" name="Revenue Growth %" />
              <Bar dataKey="expense_growth_pct" fill="#ef4444" name="Expense Growth %" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Category Revenue Pie Chart */}
        <ChartCard title="Category Revenue Breakdown" icon={ChartBarIcon} loading={loading}>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={categoryBreakdown}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ category, revenue }) => `${category}: ${formatIDR(revenue)}`}
                outerRadius={100}
                fill="#8884d8"
                dataKey="revenue"
              >
                {categoryBreakdown.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => [formatIDR(value), 'Revenue']} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Top Cashiers Leaderboard */}
        <ChartCard title="Top Performing Cashiers" icon={UserGroupIcon} loading={loading}>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={topCashiers} layout="horizontal">
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis type="number" stroke="#9CA3AF" />
              <YAxis dataKey="cashier_name" type="category" width={100} stroke="#9CA3AF" />
              <Tooltip 
                contentStyle={{ backgroundColor: '#1F2937', border: 'none', borderRadius: '8px' }}
                formatter={(value) => [formatIDR(value), 'Revenue']}
              />
              <Bar dataKey="total_revenue" fill="#8b5cf6" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Profit vs Expenses Chart */}
        <ChartCard title="Profit vs Expenses Analysis" icon={CurrencyDollarIcon} loading={loading}>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={revenueVsExpenses}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="period" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip 
                contentStyle={{ backgroundColor: '#1F2937', border: 'none', borderRadius: '8px' }}
                formatter={(value) => [formatIDR(value), '']}
              />
              <Legend />
              <Line type="monotone" dataKey="revenue" stroke="#10b981" strokeWidth={2} name="Revenue" />
              <Line type="monotone" dataKey="expenses" stroke="#ef4444" strokeWidth={2} name="Expenses" />
              <Line type="monotone" dataKey="net_profit" stroke="#3b82f6" strokeWidth={2} name="Net Profit" />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Business Intelligence Section */}
      <div className="space-y-6">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Business Intelligence</h2>
        
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Best Selling Products */}
          <ChartCard title="Best Selling Products" icon={CubeIcon} loading={loading}>
            <div className="space-y-3">
              {kpiSummary?.best_selling_products?.slice(0, 5).map((product, index) => (
                <div key={product.id} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                  <div className="flex items-center gap-3">
                    <span className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-xs font-bold ${
                      index === 0 ? 'bg-yellow-100 text-yellow-700' :
                      index === 1 ? 'bg-gray-100 text-gray-700' :
                      index === 2 ? 'bg-orange-100 text-orange-700' :
                      'bg-gray-50 text-gray-600'
                    }`}>
                      {index + 1}
                    </span>
                    <div>
                      <p className="font-medium text-gray-900 dark:text-white text-sm">{product.name}</p>
                      <p className="text-xs text-gray-600 dark:text-gray-400">{product.category}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-gray-900 dark:text-white">{formatNumber(product.total_sold)}</p>
                    <p className="text-xs text-gray-500">units sold</p>
                  </div>
                </div>
              ))}
            </div>
          </ChartCard>

          {/* Worst Selling Products */}
          <ChartCard title="Worst Selling Products" icon={ExclamationTriangleIcon} loading={loading}>
            <div className="space-y-3">
              {kpiSummary?.worst_selling_products?.slice(0, 5).map((product, index) => (
                <div key={product.id} className="flex items-center justify-between p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white text-sm">{product.name}</p>
                    <p className="text-xs text-gray-600 dark:text-gray-400">{product.category}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-red-600 dark:text-red-400">{formatNumber(product.total_sold)}</p>
                    <p className="text-xs text-red-500">units sold</p>
                  </div>
                </div>
              ))}
            </div>
          </ChartCard>

          {/* Dead Stock Products */}
          <ChartCard title="Dead Stock Products" icon={ExclamationTriangleIcon} loading={loading}>
            <div className="space-y-3">
              {deadStock.slice(0, 5).map((item) => (
                <div key={item.product_id} className="flex items-center justify-between p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white text-sm">{item.product_name}</p>
                    <p className="text-xs text-red-600 dark:text-red-400">
                      {item.days_since_last_sale === 999 ? 'Never sold' : `${item.days_since_last_sale} days`}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-red-600 dark:text-red-400">{formatNumber(item.stock_quantity)}</p>
                    <p className="text-xs text-red-500">in stock</p>
                  </div>
                </div>
              ))}
            </div>
          </ChartCard>

          {/* Low Stock Risk Products */}
          <ChartCard title="Low Stock Risk" icon={ExclamationTriangleIcon} loading={loading}>
            <div className="space-y-3">
              {kpiSummary?.low_stock_risk_products?.slice(0, 5).map((product) => (
                <div key={product.id} className={`flex items-center justify-between p-3 rounded-lg ${
                  product.risk_level === 'critical' 
                    ? 'bg-red-50 dark:bg-red-900/20' 
                    : 'bg-yellow-50 dark:bg-yellow-900/20'
                }`}>
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white text-sm">{product.name}</p>
                    <p className="text-xs text-gray-600 dark:text-gray-400">
                      Min: {formatNumber(product.min_stock_level)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className={`text-sm font-bold ${
                      product.risk_level === 'critical' 
                        ? 'text-red-600 dark:text-red-400' 
                        : 'text-yellow-600 dark:text-yellow-400'
                    }`}>
                      {formatNumber(product.stock_quantity)}
                    </p>
                    <p className="text-xs text-gray-500">in stock</p>
                  </div>
                </div>
              ))}
            </div>
          </ChartCard>

          {/* Top Profit Category */}
          <ChartCard title="Top Profit Category" icon={ArrowTrendingUpIcon} loading={loading}>
            {kpiSummary?.top_profit_category ? (
              <div className="text-center py-8">
                <div className="w-16 h-16 bg-green-100 dark:bg-green-900/20 rounded-full flex items-center justify-center mx-auto mb-4">
                  <ArrowTrendingUpIcon className="w-8 h-8 text-green-600 dark:text-green-400" />
                </div>
                <h3 className="text-lg font-bold text-gray-900 dark:text-white mb-2">
                  {kpiSummary.top_profit_category.category}
                </h3>
                <p className="text-2xl font-bold text-green-600 dark:text-green-400">
                  {formatIDR(kpiSummary.top_profit_category.profit)}
                </p>
                <p className="text-sm text-gray-600 dark:text-gray-400">Total Profit</p>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                <p>No profit data available</p>
              </div>
            )}
          </ChartCard>

          {/* Busiest Sales Hour */}
          <ChartCard title="Busiest Sales Hour" icon={ClockIcon} loading={loading}>
            {kpiSummary?.busiest_sales_hour ? (
              <div className="text-center py-8">
                <div className="w-16 h-16 bg-blue-100 dark:bg-blue-900/20 rounded-full flex items-center justify-center mx-auto mb-4">
                  <ClockIcon className="w-8 h-8 text-blue-600 dark:text-blue-400" />
                </div>
                <h3 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
                  {kpiSummary.busiest_sales_hour.hour}:00
                </h3>
                <p className="text-lg text-blue-600 dark:text-blue-400 font-semibold">
                  {formatNumber(kpiSummary.busiest_sales_hour.transaction_count)} transactions
                </p>
                <p className="text-sm text-gray-600 dark:text-gray-400">Peak hour</p>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                <p>No sales hour data available</p>
              </div>
            )}
          </ChartCard>
        </div>
      </div>

      {/* Inventory & Procurement Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Inventory Turnover */}
        {inventoryTurnover.length > 0 && (
          <ChartCard title="Inventory Turnover by Category" icon={CubeIcon} loading={loading}>
            <div className="space-y-3">
              {inventoryTurnover.map((item) => (
                <div key={item.category} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white">{item.category}</p>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      Velocity: <span className={`font-semibold ${
                        item.stock_velocity === 'fast' ? 'text-green-600' :
                        item.stock_velocity === 'moderate' ? 'text-yellow-600' :
                        'text-red-600'
                      }`}>{item.stock_velocity}</span>
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-bold text-gray-900 dark:text-white">
                      {item.turnover_ratio}x
                    </p>
                    <p className="text-xs text-gray-500">turnover ratio</p>
                  </div>
                </div>
              ))}
            </div>
          </ChartCard>
        )}

        {/* Procurement Costs */}
        {procurementCosts.length > 0 && (
          <ChartCard title="Procurement Costs by Supplier" icon={TruckIcon} loading={loading}>
            <div className="space-y-3">
              {procurementCosts.slice(0, 5).map((supplier) => (
                <div key={supplier.vendor_id} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                  <div>
                    <p className="font-medium text-gray-900 dark:text-white">{supplier.vendor_name}</p>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      {supplier.purchase_count} orders
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-bold text-gray-900 dark:text-white">
                      {formatIDR(supplier.total_spent)}
                    </p>
                    <p className="text-xs text-gray-500">
                      Avg: {formatIDR(supplier.avg_order_value)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </ChartCard>
        )}
      </div>

      {/* Dead Stock Alert */}
      {deadStock.length > 0 && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-red-900 dark:text-red-300 mb-4 flex items-center gap-2">
            <ExclamationTriangleIcon className="w-5 h-5" />
            Dead Stock Alert ({deadStock.length} items)
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {deadStock.slice(0, 6).map((item) => (
              <div key={item.product_id} className="bg-white dark:bg-gray-800 p-4 rounded-lg">
                <p className="font-medium text-gray-900 dark:text-white">{item.product_name}</p>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                  Stock: {formatNumber(item.stock_quantity)} units
                </p>
                <p className="text-sm text-red-600 dark:text-red-400 mt-1">
                  No sales for {item.days_since_last_sale === 999 ? 'ever' : `${item.days_since_last_sale} days`}
                </p>
                <p className="text-sm text-gray-700 dark:text-gray-300 mt-1">
                  Value: {formatIDR(item.estimated_inventory_value)}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

// KPI Card Component
const KPICard = ({ title, value, icon: Icon, color, trend }) => {
  const colorClasses = {
    green: 'bg-green-100 dark:bg-green-900/20 text-green-600 dark:text-green-400',
    red: 'bg-red-100 dark:bg-red-900/20 text-red-600 dark:text-red-400',
    blue: 'bg-blue-100 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400',
    purple: 'bg-purple-100 dark:bg-purple-900/20 text-purple-600 dark:text-purple-400',
    emerald: 'bg-emerald-100 dark:bg-emerald-900/20 text-emerald-600 dark:text-emerald-400',
    indigo: 'bg-indigo-100 dark:bg-indigo-900/20 text-indigo-600 dark:text-indigo-400',
    orange: 'bg-orange-100 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400',
    teal: 'bg-teal-100 dark:bg-teal-900/20 text-teal-600 dark:text-teal-400',
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6">
      <div className="flex items-center justify-between mb-4">
        <div className={`w-12 h-12 rounded-lg flex items-center justify-center ${colorClasses[color]}`}>
          <Icon className="w-6 h-6" />
        </div>
        {trend !== undefined && (
          <div className={`flex items-center gap-1 text-sm font-semibold ${
            trend >= 0 ? 'text-green-600' : 'text-red-600'
          }`}>
            {trend >= 0 ? (
              <ArrowTrendingUpIcon className="w-4 h-4" />
            ) : (
              <ArrowTrendingDownIcon className="w-4 h-4" />
            )}
            {Math.abs(trend).toFixed(1)}%
          </div>
        )}
      </div>
      <h3 className="text-sm text-gray-600 dark:text-gray-400 mb-1">{title}</h3>
      <p className="text-2xl font-bold text-gray-900 dark:text-white">{value}</p>
    </div>
  );
};

export default AnalyticsPage;
