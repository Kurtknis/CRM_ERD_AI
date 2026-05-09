import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';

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
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    console.error('Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor with retry logic
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Retry on network errors (no response) up to 2 times
    if (!error.response && originalRequest && !originalRequest._retry) {
      originalRequest._retry = (originalRequest._retry || 0) + 1;
      if (originalRequest._retry <= 2) {
        console.warn(`Retrying request (${originalRequest._retry}/2): ${originalRequest.url}`);
        await new Promise((resolve) => setTimeout(resolve, 1000 * originalRequest._retry));
        return api(originalRequest);
      }
    }

    if (error.response) {
      const { status, data } = error.response;

      // Handle 401 Unauthorized - clear credentials and redirect
      if (status === 401) {
        const errorCode = data?.code;
        console.warn(`Authentication error: ${errorCode || 'TOKEN_INVALID'}`);
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');

        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }

      // Log 422 for debugging (should be rare now)
      if (status === 422) {
        console.error('422 Unprocessable Entity - this should not happen:', data);
      }
    } else if (error.request) {
      console.error('Network error - no response received:', error.message);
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
  createSale: (data) => api.post('/sales/', data),
  getSales: (params) => api.get('/sales/', { params }),
  getSaleById: (id) => api.get(`/sales/${id}`),
  getDailySummary: (date) => api.get('/sales/daily-summary', { params: { date } }),
};

// Inventory API
export const inventoryAPI = {
  getProducts: (params) => api.get('/inventory/products', { params }),
  getProductById: (id) => api.get(`/inventory/products/${id}`),
  createProduct: (data) => api.post('/inventory/products', data),
  updateProduct: (id, data) => api.put(`/inventory/products/${id}`, data),
  deleteProduct: (id) => api.delete(`/inventory/products/${id}`),
  getLowStock: () => api.get('/inventory/low-stock'),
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
