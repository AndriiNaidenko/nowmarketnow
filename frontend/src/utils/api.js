import axios from 'axios';
import Cookies from 'js-cookie';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

// API client with cookie support
export const apiClient = axios.create({
  baseURL: API,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Get user ID from cookie
export const getUserId = () => {
  return Cookies.get('user_id');
};

// Set user ID in cookie
export const setUserId = (userId) => {
  Cookies.set('user_id', userId, { expires: 365 });
};

// Check premium status
export const checkPremiumStatus = async () => {
  try {
    const userId = getUserId();
    if (!userId) return { is_premium: false };
    
    const response = await apiClient.get('/user/status');
    return response.data;
  } catch (error) {
    console.error('Error checking premium status:', error);
    return { is_premium: false };
  }
};

// Create payment invoice
export const createPaymentInvoice = async () => {
  try {
    const token = localStorage.getItem('auth_token');
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    
    const response = await apiClient.post('/payment/create-invoice', {}, { headers });
    
    if (response.data.success && response.data.user_id) {
      setUserId(response.data.user_id);
    }
    
    return response.data;
  } catch (error) {
    console.error('Error creating invoice:', error);
    throw error;
  }
};