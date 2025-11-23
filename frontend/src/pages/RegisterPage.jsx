import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, Mail, Lock, UserPlus } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/i18n/LanguageContext';
import SEO from '@/components/SEO';

const RegisterPage = () => {
  const navigate = useNavigate();
  const { register, isAuthenticated } = useAuth();
  const { t, language } = useLanguage();
  
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Redirect if already authenticated
  React.useEffect(() => {
    if (isAuthenticated) {
      navigate('/');
    }
  }, [isAuthenticated, navigate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    // Validate
    if (password.length < 6) {
      setError(language === 'ru' ? 'Пароль должен содержать минимум 6 символов' : 'Password must be at least 6 characters');
      return;
    }

    if (password !== confirmPassword) {
      setError(language === 'ru' ? 'Пароли не совпадают' : 'Passwords do not match');
      return;
    }

    setLoading(true);

    // Use XMLHttpRequest instead of fetch to avoid middleware conflicts
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${process.env.REACT_APP_BACKEND_URL}/api/auth/register`, true);
    xhr.setRequestHeader('Content-Type', 'application/json');
    xhr.withCredentials = true; // Include cookies
    
    xhr.onload = function() {
      try {
        const data = JSON.parse(xhr.responseText);
        
        if (xhr.status === 200 && data.success) {
          // Redirect to verification page
          navigate('/verify-email', { 
            state: { 
              email
            } 
          });
        } else {
          // Show error message from server
          setError(data.detail || data.message || 'Ошибка регистрации');
          setLoading(false);
        }
      } catch (error) {
        console.error('Failed to parse response:', error);
        setError('Ошибка обработки ответа сервера');
        setLoading(false);
      }
    };
    
    xhr.onerror = function() {
      console.error('Network error');
      setError('Ошибка подключения к серверу. Проверьте интернет-соединение.');
      setLoading(false);
    };
    
    xhr.ontimeout = function() {
      console.error('Request timeout');
      setError('Превышено время ожидания. Попробуйте снова.');
      setLoading(false);
    };
    
    xhr.timeout = 10000; // 10 second timeout
    xhr.send(JSON.stringify({ email, password }));
  };

  return (
    <div className="container mx-auto px-4 py-16">
      <SEO
        title={t('auth.register.seoTitle')}
        description={t('auth.register.seoDescription')}
      />

      <Card className="max-w-md mx-auto">
        <CardHeader>
          <CardTitle className="text-2xl text-center flex items-center justify-center gap-2">
            <UserPlus className="w-6 h-6" />
            {t('auth.register.title')}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}

            <div className="space-y-2">
              <label className="text-sm font-medium">{t('auth.register.email')}</label>
              <div className="relative">
                <Mail className="absolute left-3 top-3 w-4 h-4 text-gray-400" />
                <Input
                  type="email"
                  placeholder="your@email.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className="pl-10"
                  disabled={loading}
                />
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">{t('auth.register.password')}</label>
              <div className="relative">
                <Lock className="absolute left-3 top-3 w-4 h-4 text-gray-400" />
                <Input
                  type="password"
                  placeholder="Min 6 characters"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={6}
                  className="pl-10"
                  disabled={loading}
                />
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">{t('auth.register.confirmPassword')}</label>
              <div className="relative">
                <Lock className="absolute left-3 top-3 w-4 h-4 text-gray-400" />
                <Input
                  type="password"
                  placeholder={t('auth.register.confirmPassword')}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                  className="pl-10"
                  disabled={loading}
                />
              </div>
            </div>

            <Button
              type="submit"
              className="w-full"
              disabled={loading}
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin mr-2" />
                  {t('auth.register.submitButton')}...
                </>
              ) : (
                t('auth.register.submitButton')
              )}
            </Button>

            <div className="text-center text-sm text-gray-400">
              {t('auth.register.hasAccount')}{' '}
              <Link
                to="/login"
                className="text-cyan-400 hover:text-cyan-300"
              >
                {t('auth.register.loginLink')}
              </Link>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};

export default RegisterPage;
