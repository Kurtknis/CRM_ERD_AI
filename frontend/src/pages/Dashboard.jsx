import { useState, useEffect } from 'react';
import { dashboardAPI, inventoryAPI, analyticsAPI } from '../utils/api';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import toast from 'react-hot-toast';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [lowStock, setLowStock] = useState([]);
  const [salesChart, setSalesChart] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const [statsRes, lowStockRes, salesChartRes] = await Promise.all([
        dashboardAPI.getStats(),
        inventoryAPI.getLowStock(),
        analyticsAPI.getSalesChart({ days: 7 }),
      ]);

      setStats(statsRes.data);
      setLowStock(lowStockRes.data);
      setSalesChart(salesChartRes.data);
    } catch (error) {
      toast.error('Failed to load dashboard data');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">Welcome back! Here's your business overview.</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Today's Revenue */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Today's Revenue</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-2">
                ${stats?.today?.revenue?.toFixed(2) || '0.00'}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                {stats?.today?.transactions || 0} transactions
              </p>
            </div>
            <div className="w-12 h-12 bg-green-100 dark:bg-green-900/20 rounded-lg flex items-center justify-center">
              <span className="text-2xl"></span>
            </div>
          </div>
        </div>

        {/* Monthly Revenue */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Monthly Revenue</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-2">
                ${stats?.monthly?.revenue?.toFixed(2) || '0.00'}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                {stats?.monthly?.transactions || 0} transactions
              </p>
            </div>
            <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900/20 rounded-lg flex items-center justify-center">
              <span className="text-2xl"></span>
            </div>
          </div>
        </div>

        {/* Total Products */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Total Products</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-2">
                {stats?.inventory?.total_products || 0}
              </p>
              <p className="text-sm text-red-500 mt-1">
                {stats?.inventory?.low_stock_count || 0} low stock
              </p>
            </div>
            <div className="w-12 h-12 bg-purple-100 dark:bg-purple-900/20 rounded-lg flex items-center justify-center">
              <span className="text-2xl">📦</span>
            </div>
          </div>
        </div>

        {/* Active Employees */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">Active Employees</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-2">
                {stats?.employees?.total_active || 0}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">Team members</p>
            </div>
            <div className="w-12 h-12 bg-yellow-100 dark:bg-yellow-900/20 rounded-lg flex items-center justify-center">
              <span className="text-2xl">👥</span>
            </div>
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Sales Chart */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-200 dark:border-gray-700">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Sales Trend (Last 7 Days)</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={salesChart}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="revenue" stroke="#ef4444" strokeWidth={2} name="Revenue ($)" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Financial Summary */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-200 dark:border-gray-700">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Financial Summary (This Month)</h3>
          <div className="space-y-4">
            <div className="flex justify-between items-center p-4 bg-green-50 dark:bg-green-900/10 rounded-lg">
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Total Revenue</span>
              <span className="text-lg font-bold text-green-600 dark:text-green-400">
                ${stats?.finance?.total_revenue?.toFixed(2) || '0.00'}
              </span>
            </div>
            <div className="flex justify-between items-center p-4 bg-red-50 dark:bg-red-900/10 rounded-lg">
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Total Expenses</span>
              <span className="text-lg font-bold text-red-600 dark:text-red-400">
                ${stats?.finance?.total_expenses?.toFixed(2) || '0.00'}
              </span>
            </div>
            <div className="flex justify-between items-center p-4 bg-blue-50 dark:bg-blue-900/10 rounded-lg">
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Gross Profit</span>
              <span className="text-lg font-bold text-blue-600 dark:text-blue-400">
                ${stats?.finance?.gross_profit?.toFixed(2) || '0.00'}
              </span>
            </div>
            <div className="flex justify-between items-center p-4 bg-purple-50 dark:bg-purple-900/10 rounded-lg">
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Net Profit</span>
              <span className="text-lg font-bold text-purple-600 dark:text-purple-400">
                ${stats?.finance?.net_profit?.toFixed(2) || '0.00'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Low Stock Alert */}
      {lowStock.length > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-red-200 dark:border-red-900">
          <h3 className="text-lg font-semibold text-red-600 dark:text-red-400 mb-4">Low Stock Alert</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {lowStock.slice(0, 6).map((product) => (
              <div key={product.id} className="p-4 bg-red-50 dark:bg-red-900/10 rounded-lg">
                <p className="font-medium text-gray-900 dark:text-white">{product.name}</p>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                  Stock: <span className="font-semibold text-red-600">{product.stock_quantity}</span> / {product.low_stock_threshold}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default Dashboard;
