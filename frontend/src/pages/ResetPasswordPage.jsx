import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Lock, Eye, EyeOff } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import SEO from '@/components/SEO';
import { useLanguage } from '@/i18n/LanguageContext';

const ResetPasswordPage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { language } = useLanguage();
  
  const email = location.state?.email || '';
  
  const [code, setCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    // Validate passwords match
    if (newPassword !== confirmPassword) {
      setError(language === 'ru' ? 'Пароли не совпадают' : 'Passwords do not match');
      return;
    }

    // Validate password strength
    if (newPassword.length < 8) {
      setError(language === 'ru' ? 'Пароль должен быть минимум 8 символов' : 'Password must be at least 8 characters');
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${BACKEND_URL}/api/auth/reset-password`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include',
        body: JSON.stringify({ 
          email, 
          code, 
          new_password: newPassword 
        }),
      });

      const data = await response.json();

      if (response.ok) {
        // Success - redirect to login
        alert(language === 'ru' 
          ? '✓ Пароль успешно изменен! Теперь вы можете войти с новым паролем.'
          : '✓ Password changed successfully! You can now login with your new password.');
        navigate('/login');
      } else {
        setError(data.detail || (language === 'ru' ? 'Ошибка смены пароля' : 'Error changing password'));
      }
    } catch (err) {
      setError(language === 'ru' ? 'Ошибка подключения к серверу' : 'Server connection error');
    } finally {
      setLoading(false);
    }
  };

  if (!email) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-[#0a0a0f] to-[#1a1a2e] flex items-center justify-center px-4">
        <Card className="w-full max-w-md bg-gradient-to-br from-[#1a1a1f] to-[#252530] border-cyan-500/30">
          <CardContent className="pt-6">
            <p className="text-gray-400 text-center mb-4">
              {language === 'ru' 
                ? 'Email не указан. Пожалуйста, начните с запроса восстановления пароля.'
                : 'Email not provided. Please start from password recovery request.'}
            </p>
            <button
              onClick={() => navigate('/forgot-password')}
              className="w-full py-3 bg-gradient-to-r from-cyan-500 to-blue-500 text-white font-semibold rounded-lg hover:shadow-lg hover:shadow-cyan-500/50 transition-all"
            >
              {language === 'ru' ? 'Запросить код' : 'Request Code'}
            </button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <>
      <SEO 
        title={language === 'ru' ? 'Новый пароль | Market Now' : 'New Password | Market Now'}
        description={language === 'ru' ? 'Установите новый пароль' : 'Set your new password'}
      />

      <div className="min-h-screen bg-gradient-to-b from-[#0a0a0f] to-[#1a1a2e] flex items-center justify-center px-4 py-12">
        <Card className="w-full max-w-md bg-gradient-to-br from-[#1a1a1f] to-[#252530] border-cyan-500/30">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30">
                <Lock className="w-6 h-6 text-cyan-400" />
              </div>
              <CardTitle className="text-2xl text-gray-100">
                {language === 'ru' ? 'Установите новый пароль' : 'Set New Password'}
              </CardTitle>
            </div>
          </CardHeader>

          <CardContent className="space-y-6">
            <div className="bg-cyan-50/10 border border-cyan-500/30 rounded-lg p-4">
              <p className="text-cyan-400 text-sm">
                {language === 'ru' 
                  ? `Код восстановления отправлен на: ${email}`
                  : `Recovery code sent to: ${email}`}
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {error && (
                <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3">
                  <p className="text-red-400 text-sm">{error}</p>
                </div>
              )}

              {/* Verification Code */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">
                  {language === 'ru' ? 'Код восстановления' : 'Recovery Code'}
                </label>
                <input
                  type="text"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="123456"
                  required
                  maxLength={6}
                  className="w-full px-4 py-3 bg-[#2a2a35] border border-gray-700 rounded-lg focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 text-gray-100 text-center text-2xl font-mono tracking-widest"
                />
              </div>

              {/* New Password */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">
                  {language === 'ru' ? 'Новый пароль' : 'New Password'}
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="••••••••"
                    required
                    minLength={8}
                    className="w-full px-4 py-3 bg-[#2a2a35] border border-gray-700 rounded-lg focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 text-gray-100 pr-12"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-300"
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                <p className="text-xs text-gray-500">
                  {language === 'ru' ? 'Минимум 8 символов' : 'Minimum 8 characters'}
                </p>
              </div>

              {/* Confirm Password */}
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">
                  {language === 'ru' ? 'Подтвердите пароль' : 'Confirm Password'}
                </label>
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
                  required
                  className="w-full px-4 py-3 bg-[#2a2a35] border border-gray-700 rounded-lg focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 text-gray-100"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 bg-gradient-to-r from-cyan-500 to-blue-500 text-white font-semibold rounded-lg hover:shadow-lg hover:shadow-cyan-500/50 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading 
                  ? (language === 'ru' ? 'Изменение...' : 'Changing...') 
                  : (language === 'ru' ? 'Изменить пароль' : 'Change Password')}
              </button>
            </form>
          </CardContent>
        </Card>
      </div>
    </>
  );
};

export default ResetPasswordPage;
