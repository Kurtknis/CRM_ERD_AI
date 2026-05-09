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

  const value = {
    user,
    loading,
    login,
    logout,
    hasRole,
    isAuthenticated: !!user,
    apiHealthy,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
