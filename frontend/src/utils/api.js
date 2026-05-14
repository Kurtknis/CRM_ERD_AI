import axios from 'axios';
import toast from 'react-hot-toast';
import * as authUtil from './auth';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000/api';

console.log('API Client initialized with base URL:', API_BASE_URL);

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000,
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    // Get token using the auth utility
    const token = authUtil.getToken();
    
    if (token) {
      // Inject Bearer token into Authorization header
      config.headers.Authorization = `Bearer ${token}`;
      console.debug(`[API] Request to ${config.url} - Token attached (${token.substring(0, 20)}...)`);
    } else if (config.url !== '/auth/login' && config.url !== '/auth/register') {
      // Non-auth endpoints should have token (except login/register)
      console.warn(`[API] Request to ${config.url} - No token available`);
    }
    
    return config;
  },
  (error) => {
    console.error('[API] Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor with retry logic
api.interceptors.response.use(
  (response) => {
    console.debug(`[API] Response from ${response.config.url} - Status ${response.status}`);
    return response;
  },
  async (error) => {
    const originalRequest = error.config;

    // Retry on network errors (no response) up to 2 times
    if (!error.response && originalRequest && !originalRequest._retry) {
      originalRequest._retry = (originalRequest._retry || 0) + 1;
      if (originalRequest._retry <= 2) {
        console.warn(`[API] Retrying request (${originalRequest._retry}/2): ${originalRequest.url}`);
        await new Promise((resolve) => setTimeout(resolve, 1000 * originalRequest._retry));
        return api(originalRequest);
      }
    }

    if (error.response) {
      const { status, data } = error.response;
      const message = data?.message || data?.error || data?.details?.message || 'Request failed';
      const code = data?.code;
      error.userMessage = message;
      console.error('[API ERROR]', {
        url: originalRequest?.url,
        method: originalRequest?.method,
        status,
        data,
      });

      // Handle 401 Unauthorized - clear credentials and redirect
      if (status === 401) {
        console.warn(`[API] Authentication error (${code || 'TOKEN_INVALID'}) on ${originalRequest.url}: ${message}`);
        
        // Clear all auth data using auth utility
        authUtil.removeToken();
        
        toast.error(message || 'Session expired. Please login again.');
        
        if (window.location.pathname !== '/login') {
          console.log('[API] Redirecting to login');
          window.location.href = '/login';
        }
      }

      // Handle 403 Forbidden - insufficient permissions
      if (status === 403) {
        console.warn('[API] Access forbidden:', data);
        toast.error(message || 'Forbidden');
        const event = new CustomEvent('api:forbidden', { detail: data });
        window.dispatchEvent(event);
      }

      // Handle 404 Not Found
      if (status === 404) {
        console.warn('[API] Resource not found:', data);
      }

      // Handle 500 Internal Server Error
      if (status === 500) {
        console.error('[API] Server error:', data);
        toast.error(message || 'Server error. Try again.');
      }

      // Log 422 for debugging (should be rare now)
      if (status === 422) {
        console.error('[API] 422 Unprocessable Entity - this should not happen:', data);
      }
    } else if (error.request) {
      console.error('[API] Network error - no response received:', error.message);
      toast.error('Network error. Check connection.');
    }

    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: (username, password) => api.post('/auth/login', { username, password }),
  register: (data) => api.post('/auth/register', data),
  logout: () => api.post('/auth/logout'),
  getCurrentUser: () => api.get('/auth/me'),
  testLogin: (username, password) => api.post('/auth/test-login', { username, password }),
};

// Health check
export const healthAPI = {
  check: () => api.get('/health'),
};

// Sales API
export const salesAPI = {
  checkout: (data) => api.post('/sales/checkout', data),
  createSale: (data) => api.post('/sales', data),
  getSales: (params) => api.get('/sales/', { params }),
  getSaleById: (id) => api.get(`/sales/${id}`),
  getDailySummary: (date) => api.get('/sales/daily-summary', { params: { date } }),
  getReceipt: (receiptNumber) => api.get(`/sales/receipt/${receiptNumber}`),
};

// Inventory API
export const inventoryAPI = {
  getProducts: (params) => api.get('/inventory/products', { params }),
  getProductById: (id) => api.get(`/inventory/products/${id}`),
  createProduct: (data) => api.post('/inventory/products', data),
  updateProduct: (id, data) => api.put(`/inventory/products/${id}`, data),
  deleteProduct: (id) => api.delete(`/inventory/products/${id}`),
  getLowStock: () => api.get('/inventory/low-stock'),
  getStockAlerts: () => api.get('/inventory/stock-alerts'),
  getMovements: (params) => api.get('/inventory/movements', { params }),
};

// Finance API
export const financeAPI = {
  createExpense: (data) => api.post('/finance/expenses', data),
  getTransactions: (params) => api.get('/finance/transactions', { params }),
  getSummary: (params) => api.get('/finance/summary', { params }),
  getMonthlyAnalytics: (params) => api.get('/finance/monthly-analytics', { params }),
  getExpensesByCategory: (params) => api.get('/finance/expenses-by-category', { params }),
};

// Employee API
export const employeeAPI = {
  getEmployees: (params) => api.get('/employees/', { params }),
  getEmployeeById: (id) => api.get(`/employees/${id}`),
  createEmployee: (data) => api.post('/employees/', data),
  updateEmployee: (id, data) => api.put(`/employees/${id}`, data),
  deleteEmployee: (id) => api.delete(`/employees/${id}`),
};

// Procurement API
export const procurementAPI = {
  getVendors: (params) => api.get('/procurement/vendors', { params }),
  createVendor: (data) => api.post('/procurement/vendors', data),
  getPurchaseRequests: (params) => api.get('/procurement/purchase-requests', { params }),
  createPurchaseRequest: (data) => api.post('/procurement/purchase-requests', data),
  approvePurchaseRequest: (id) => api.post(`/procurement/purchase-requests/${id}/approve`),
  rejectPurchaseRequest: (id, notes) => api.post(`/procurement/purchase-requests/${id}/reject`, { notes }),
};

// Analytics API
export const analyticsAPI = {
  getTopProducts: (params) => api.get('/analytics/top-products', { params }),
  getSalesChart: (params) => api.get('/analytics/sales-chart', { params }),
  getCategoryBreakdown: () => api.get('/analytics/category-breakdown'),
  getHourlySales: (params) => api.get('/analytics/hourly-sales', { params }),
  getTopCashiers: (params) => api.get('/analytics/top-cashiers', { params }),
  getProfitMargin: (params) => api.get('/analytics/profit-margin', { params }),
  getDeadStock: (params) => api.get('/analytics/dead-stock', { params }),
  getMonthlyGrowth: (params) => api.get('/analytics/monthly-growth', { params }),
  getRevenueVsExpenses: (params) => api.get('/analytics/revenue-vs-expenses', { params }),
  getInventoryTurnover: (params) => api.get('/analytics/inventory-turnover', { params }),
  getProcurementCosts: (params) => api.get('/analytics/procurement-costs', { params }),
  getKPISummary: () => api.get('/analytics/kpi-summary'),
  getBusinessIntelligence: (params) => api.get('/analytics/business-intelligence', { params }),
  getInsights: (params) => api.get('/analytics/insights', { params }),
  getForecast: (params) => api.get('/analytics/forecast', { params }),
  refreshAggregations: (data) => api.post('/analytics/aggregations/refresh', data),
  exportExcel: (params) => api.get('/export/analytics/excel', { params, responseType: 'blob' }),
  exportPdf: (params) => api.get('/export/analytics/pdf', { params, responseType: 'blob' }),
};

// Dashboard API
export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
};

// Audit API
export const auditAPI = {
  getLogs: (params) => api.get('/audit/logs', { params }),
};

export default api;
