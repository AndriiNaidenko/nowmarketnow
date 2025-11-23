import React, { createContext, useContext, useState, useEffect } from 'react';
import { apiClient } from '@/utils/api';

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
  const [token, setToken] = useState(localStorage.getItem('auth_token'));

  // Load user on mount (run only once)
  useEffect(() => {
    const savedToken = localStorage.getItem('auth_token');
    if (savedToken) {
      setToken(savedToken);
      loadUserWithToken(savedToken);
    } else {
      setLoading(false);
    }
  }, []);

  const loadUserWithToken = async (authToken) => {
    try {
      const response = await apiClient.get('/auth/me', {
        headers: {
          Authorization: `Bearer ${authToken}`
        }
      });
      setUser(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Error loading user:', error);
      // Token invalid - clear it
      localStorage.removeItem('auth_token');
      setToken(null);
      setUser(null);
      setLoading(false);
    }
  };

  const loadUser = () => {
    const savedToken = localStorage.getItem('auth_token');
    if (savedToken) {
      loadUserWithToken(savedToken);
    }
  };

  const register = async (email, password) => {
    try {
      const response = await apiClient.post('/auth/register', {
        email,
        password
      });

      if (response.data.success) {
        const { access_token, user } = response.data;
        localStorage.setItem('auth_token', access_token);
        setToken(access_token);
        setUser(user);
        return { success: true };
      }
    } catch (error) {
      console.error('Registration error:', error);
      return {
        success: false,
        error: error.response?.data?.detail || 'Ошибка регистрации'
      };
    }
  };

  const login = async (email, password) => {
    try {
      const response = await apiClient.post('/auth/login', {
        email,
        password
      });

      if (response.data.success) {
        const { access_token, user } = response.data;
        localStorage.setItem('auth_token', access_token);
        setToken(access_token);
        setUser(user);
        return { success: true };
      }
    } catch (error) {
      console.error('Login error:', error);
      return {
        success: false,
        error: error.response?.data?.detail || 'Ошибка входа'
      };
    }
  };

  const logout = () => {
    localStorage.removeItem('auth_token');
    setToken(null);
    setUser(null);
  };

  const requestPasswordReset = async (email) => {
    try {
      const response = await apiClient.post('/auth/request-reset', { email });
      return { success: true, message: response.data.message };
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.detail || 'Ошибка запроса'
      };
    }
  };

  const resetPassword = async (token, newPassword) => {
    try {
      const response = await apiClient.post('/auth/reset-password', {
        token,
        new_password: newPassword
      });
      return { success: true, message: response.data.message };
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.detail || 'Ошибка сброса пароля'
      };
    }
  };

  const value = {
    user,
    token,
    loading,
    isAuthenticated: !!user,
    isPremium: user?.is_premium || false,
    register,
    login,
    logout,
    requestPasswordReset,
    resetPassword,
    refreshUser: loadUser
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export default AuthContext;
