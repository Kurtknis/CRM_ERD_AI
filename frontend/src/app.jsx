import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/auth/ProtectedRoute';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import POSPage from './pages/POSPage';
import InventoryPage from './pages/InventoryPage';
import FinancePage from './pages/FinancePage';
import EmployeesPage from './pages/EmployeesPage';
import ProcurementPage from './pages/ProcurementPage';
import AnalyticsPage from './pages/AnalyticsPage';
import AuditLogsPage from './pages/AuditLogsPage';
import UnauthorizedPage from './pages/UnauthorizedPage';
import Layout from './components/Layout';

function App() {
  return (
    <AuthProvider>
      <Router>
        <Toaster position="top-right" />
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/unauthorized" element={<UnauthorizedPage />} />
          
          <Route
            path="/"
            element={
              <ProtectedRoute allowedRoles={['admin', 'manager', 'cashier', 'finance', 'procurement']}>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Dashboard />} />
            <Route 
              path="pos" 
              element={
                <ProtectedRoute allowedRoles={['admin', 'cashier']}>
                  <POSPage />
                </ProtectedRoute>
              } 
            />
            <Route 
              path="inventory" 
              element={
                <ProtectedRoute allowedRoles={['admin', 'cashier', 'procurement']}>
                  <InventoryPage />
                </ProtectedRoute>
              } 
            />
            <Route 
              path="finance" 
              element={
                <ProtectedRoute allowedRoles={['admin', 'finance']}>
                  <FinancePage />
                </ProtectedRoute>
              } 
            />
            <Route 
              path="employees" 
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <EmployeesPage />
                </ProtectedRoute>
              } 
            />
            <Route 
              path="procurement" 
              element={
                <ProtectedRoute allowedRoles={['admin', 'procurement']}>
                  <ProcurementPage />
                </ProtectedRoute>
              } 
            />
            <Route 
              path="analytics" 
              element={
                <ProtectedRoute allowedRoles={['admin', 'finance']}>
                  <AnalyticsPage />
                </ProtectedRoute>
              } 
            />
            <Route 
              path="audit" 
              element={
                <ProtectedRoute allowedRoles={['admin']}>
                  <AuditLogsPage />
                </ProtectedRoute>
              } 
            />
          </Route>
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;
