import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authAPI, healthAPI } from '../utils/api';
import toast from 'react-hot-toast';

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [apiHealthy, setApiHealthy] = useState(false);

  // Check API health on mount
  useEffect(() => {
    const checkHealth = async () => {
      try {
        await healthAPI.check();
        setApiHealthy(true);
      } catch {
        setApiHealthy(false);
      }
    };
    checkHealth();
  }, []);

  // Validate stored token and restore session
  useEffect(() => {
    const validateSession = async () => {
      const token = localStorage.getItem('access_token');
      const savedUser = localStorage.getItem('user');

      if (token && savedUser) {
        try {
          const parsedUser = JSON.parse(savedUser);
          // Verify token is still valid by calling /auth/me
          const response = await authAPI.getCurrentUser();
          if (response.data) {
            setUser(response.data);
            // Update stored user data in case it changed
            localStorage.setItem('user', JSON.stringify(response.data));
          } else {
            throw new Error('Invalid user data');
          }
        } catch (error) {
          console.warn('AuthContext: Session validation failed, clearing credentials');
          localStorage.removeItem('access_token');
          localStorage.removeItem('user');
          setUser(null);
        }
      }
      setLoading(false);
    };

    validateSession();
  }, []);

  const login = useCallback(async (username, password) => {
    try {
      const response = await authAPI.login(username, password);
      const { access_token, refresh_token, user: userData } = response.data;

      if (!access_token || !userData) {
        toast.error('Invalid server response');
        return false;
      }

      localStorage.setItem('access_token', access_token);
      if (refresh_token) {
        localStorage.setItem('refresh_token', refresh_token);
      }
      localStorage.setItem('user', JSON.stringify(userData));
      setUser(userData);

      toast.success(`Welcome back, ${userData.username}!`);
      return true;
    } catch (error) {
      const errorMessage = error.response?.data?.error ||
                          error.message ||
                          'Login failed. Please try again.';
      toast.error(errorMessage);
      return false;
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await authAPI.logout();
    } catch (error) {
      // Ignore logout errors
    } finally {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
      setUser(null);
      toast.success('Logged out successfully');
    }
  }, []);

  const hasRole = useCallback((roles) => {
    if (!user) return false;
    if (Array.isArray(roles)) {
      return roles.includes(user.role);
    }
    return user.role === roles;
  }, [user]);

  const hasAnyRole = useCallback((roles) => {
    if (!user || !Array.isArray(roles)) return false;
    return roles.includes(user.role);
  }, [user]);

  const canAccess = useCallback((module, action = null) => {
    if (!user) return false;
    
    // Role permissions matrix (matches backend)
    const rolePermissions = {
      admin: {
        modules: ['dashboard', 'pos', 'inventory', 'finance', 'employees', 
                 'procurement', 'analytics', 'audit', 'reports'],
        actions: ['create', 'read', 'update', 'delete', 'approve', 'export']
      },
      manager: {
        modules: ['dashboard', 'analytics', 'employees', 'procurement', 
                 'reports', 'inventory'],
        actions: ['read', 'update', 'approve', 'export']
      },
      cashier: {
        modules: ['pos', 'sales_history'],
        actions: ['create', 'read']
      },
      finance: {
        modules: ['finance', 'analytics', 'reports', 'dashboard'],
        actions: ['create', 'read', 'update', 'export']
      },
      procurement: {
        modules: ['procurement', 'inventory', 'dashboard'],
        actions: ['create', 'read', 'update']
      }
    };

    const permissions = rolePermissions[user.role];
    if (!permissions) return false;

    // Check module access
    if (!permissions.modules.includes(module)) return false;

    // Check action permission if specified
    if (action && !permissions.actions.includes(action)) return false;

    return true;
  }, [user]);

  const getUserPermissions = useCallback(() => {
    if (!user) return { modules: [], actions: [] };
    
    const rolePermissions = {
      admin: {
        modules: ['dashboard', 'pos', 'inventory', 'finance', 'employees', 
                 'procurement', 'analytics', 'audit', 'reports'],
        actions: ['create', 'read', 'update', 'delete', 'approve', 'export']
      },
      manager: {
        modules: ['dashboard', 'analytics', 'employees', 'procurement', 
                 'reports', 'inventory'],
        actions: ['read', 'update', 'approve', 'export']
      },
      cashier: {
        modules: ['pos', 'sales_history'],
        actions: ['create', 'read']
      },
      finance: {
        modules: ['finance', 'analytics', 'reports', 'dashboard'],
        actions: ['create', 'read', 'update', 'export']
      },
      procurement: {
        modules: ['procurement', 'inventory', 'dashboard'],
        actions: ['create', 'read', 'update']
      }
    };

    return rolePermissions[user.role] || { modules: [], actions: [] };
  }, [user]);

  const value = {
    user,
    loading,
    login,
    logout,
    hasRole,
    hasAnyRole,
    canAccess,
    getUserPermissions,
    isAuthenticated: !!user,
    apiHealthy,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
