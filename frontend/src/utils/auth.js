/**
 * Authentication Utility Functions
 * Centralized token and authentication state management
 */

const TOKEN_KEY = 'access_token';
const REFRESH_TOKEN_KEY = 'refresh_token';
const USER_KEY = 'user';

/**
 * Save access token to localStorage
 * @param {string} token - JWT access token
 */
export const saveToken = (token) => {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  }
};

/**
 * Save refresh token to localStorage
 * @param {string} token - JWT refresh token
 */
export const saveRefreshToken = (token) => {
  if (token) {
    localStorage.setItem(REFRESH_TOKEN_KEY, token);
  }
};

/**
 * Get access token from localStorage
 * @returns {string|null} - Access token or null
 */
export const getToken = () => {
  return localStorage.getItem(TOKEN_KEY);
};

/**
 * Get refresh token from localStorage
 * @returns {string|null} - Refresh token or null
 */
export const getRefreshToken = () => {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
};

/**
 * Save user data to localStorage
 * @param {object} user - User data object
 */
export const saveUser = (user) => {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }
};

/**
 * Get user data from localStorage
 * @returns {object|null} - Parsed user object or null
 */
export const getUser = () => {
  const user = localStorage.getItem(USER_KEY);
  return user ? JSON.parse(user) : null;
};

/**
 * Check if user is authenticated (has valid token)
 * @returns {boolean} - True if user has access token, false otherwise
 */
export const isAuthenticated = () => {
  return !!getToken();
};

/**
 * Get authorization header value
 * @returns {string|null} - "Bearer <token>" or null
 */
export const getAuthHeader = () => {
  const token = getToken();
  return token ? `Bearer ${token}` : null;
};

/**
 * Clear all authentication data
 */
export const removeToken = () => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
};

/**
 * Clear only the access token (keep user data)
 */
export const clearAccessToken = () => {
  localStorage.removeItem(TOKEN_KEY);
};

/**
 * Check if token exists and is not empty
 * @returns {boolean} - True if token exists and is valid
 */
export const hasValidToken = () => {
  const token = getToken();
  return token && token.length > 0;
};

/**
 * Get user role from localStorage
 * @returns {string|null} - User role or null
 */
export const getUserRole = () => {
  const user = getUser();
  return user ? user.role : null;
};

/**
 * Check if user has a specific role
 * @param {string} role - Role to check
 * @returns {boolean} - True if user has role
 */
export const hasRole = (role) => {
  const userRole = getUserRole();
  return userRole === role;
};

/**
 * Check if user has any of the provided roles
 * @param {string[]} roles - Array of roles to check
 * @returns {boolean} - True if user has any of the roles
 */
export const hasAnyRole = (roles) => {
  if (!Array.isArray(roles)) return false;
  const userRole = getUserRole();
  return roles.includes(userRole);
};

/**
 * Get user ID
 * @returns {number|null} - User ID or null
 */
export const getUserId = () => {
  const user = getUser();
  return user ? user.id : null;
};

/**
 * Get user username
 * @returns {string|null} - Username or null
 */
export const getUsername = () => {
  const user = getUser();
  return user ? user.username : null;
};

export default {
  saveToken,
  saveRefreshToken,
  getToken,
  getRefreshToken,
  saveUser,
  getUser,
  isAuthenticated,
  getAuthHeader,
  removeToken,
  clearAccessToken,
  hasValidToken,
  getUserRole,
  hasRole,
  hasAnyRole,
  getUserId,
  getUsername,
};
