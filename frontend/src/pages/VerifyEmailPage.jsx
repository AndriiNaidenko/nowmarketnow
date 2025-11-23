import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, Mail, CheckCircle, RefreshCw } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { apiClient } from '@/utils/api';
import SEO from '@/components/SEO';

const VerifyEmailPage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  
  const email = location.state?.email || '';
  
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const handleVerify = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      const response = await apiClient.post('/auth/verify-email', {
        email,
        code
      });

      if (response.data.success) {
        setSuccess('Email подтвержден! Перенаправление...');
        
        // Save token and update auth context
        if (response.data.access_token) {
          localStorage.setItem('auth_token', response.data.access_token);
        }
        
        setTimeout(() => {
          navigate('/');
          window.location.reload(); // Reload to update auth state
        }, 1500);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Ошибка верификации');
      setLoading(false);
    }
  };

  const handleResendCode = async () => {
    setError('');
    setSuccess('');
    setResending(true);

    try {
      const response = await apiClient.post('/auth/resend-verification', {
        email
      });

      if (response.data.success) {
        setSuccess('Новый код отправлен на ваш email!');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Ошибка отправки кода');
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="container mx-auto px-4 py-16">
      <SEO
        title="Подтверждение Email | Market Now"
        description="Подтвердите ваш email адрес"
      />

      <Card className="max-w-md mx-auto">
        <CardHeader>
          <CardTitle className="text-2xl text-center flex items-center justify-center gap-2">
            <Mail className="w-6 h-6 text-cyan-400" />
            Подтверждение Email
          </CardTitle>
        </CardHeader>
        <CardContent>
          {success ? (
            <div className="text-center space-y-4">
              <CheckCircle className="w-16 h-16 text-green-500 mx-auto" />
              <Alert className="bg-green-50 border-green-200">
                <AlertDescription className="text-green-800">
                  {success}
                </AlertDescription>
              </Alert>
            </div>
          ) : (
            <form onSubmit={handleVerify} className="space-y-4">
              <div className="bg-cyan-50 border border-cyan-200 rounded-lg p-4 text-sm">
                <p className="text-cyan-900">
                  Мы отправили 6-значный код на:<br />
                  <strong className="font-mono">{email}</strong>
                </p>
                <p className="text-cyan-700 mt-2">
                  Код действителен 15 минут.
                </p>
              </div>

              {error && (
                <Alert variant="destructive">
                  <AlertDescription>{error}</AlertDescription>
                </Alert>
              )}

              <div className="space-y-2">
                <label className="text-sm font-medium">Код верификации</label>
                <Input
                  type="text"
                  placeholder="000000"
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  required
                  maxLength={6}
                  className="text-center text-2xl font-mono tracking-widest"
                  disabled={loading}
                  autoFocus
                />
                <p className="text-xs text-gray-400 text-center">
                  Введите 6-значный код из письма
                </p>
              </div>

              <Button
                type="submit"
                className="w-full"
                disabled={loading || code.length !== 6}
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin mr-2" />
                    Проверка...
                  </>
                ) : (
                  'Подтвердить Email'
                )}
              </Button>

              <div className="text-center space-y-2">
                <p className="text-sm text-gray-400">
                  Не получили код?
                </p>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleResendCode}
                  disabled={resending}
                >
                  {resending ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin mr-2" />
                      Отправка...
                    </>
                  ) : (
                    <>
                      <RefreshCw className="w-4 h-4 mr-2" />
                      Отправить новый код
                    </>
                  )}
                </Button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default VerifyEmailPage;
