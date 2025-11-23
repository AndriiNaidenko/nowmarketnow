import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Mail, ArrowLeft } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import SEO from '@/components/SEO';
import { useLanguage } from '@/i18n/LanguageContext';

const ForgotPasswordPage = () => {
  const navigate = useNavigate();
  const { language } = useLanguage();
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

  const handleSubmit = (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    // Use XMLHttpRequest to avoid middleware conflicts
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${BACKEND_URL}/api/auth/request-password-reset`, true);
    xhr.setRequestHeader('Content-Type', 'application/json');
    xhr.withCredentials = true;

    xhr.onload = function() {
      setLoading(false);
      try {
        const data = JSON.parse(xhr.responseText);
        
        if (xhr.status === 200) {
          setSuccess(true);
          // Redirect to reset page after 2 seconds
          setTimeout(() => {
            navigate('/reset-password', { state: { email } });
          }, 2000);
        } else {
          setError(data.detail || (language === 'ru' ? 'Ошибка отправки кода' : 'Error sending code'));
        }
      } catch (err) {
        setError(language === 'ru' ? 'Ошибка обработки ответа' : 'Error processing response');
      }
    };

    xhr.onerror = function() {
      setLoading(false);
      setError(language === 'ru' ? 'Ошибка подключения к серверу' : 'Server connection error');
    };

    xhr.ontimeout = function() {
      setLoading(false);
      setError(language === 'ru' ? 'Превышено время ожидания' : 'Request timeout');
    };

    xhr.timeout = 10000;
    xhr.send(JSON.stringify({ email }));
  };

  return (
    <>
      <SEO 
        title={language === 'ru' ? 'Восстановление пароля | Market Now' : 'Password Recovery | Market Now'}
        description={language === 'ru' ? 'Восстановите доступ к аккаунту' : 'Recover your account access'}
      />

      <div className="min-h-screen bg-gradient-to-b from-[#0a0a0f] to-[#1a1a2e] flex items-center justify-center px-4 py-12">
        <Card className="w-full max-w-md bg-gradient-to-br from-[#1a1a1f] to-[#252530] border-cyan-500/30">
          <CardHeader>
            <Link 
              to="/login"
              className="flex items-center gap-2 text-gray-400 hover:text-cyan-400 transition-colors mb-4"
            >
              <ArrowLeft className="w-4 h-4" />
              <span>{language === 'ru' ? 'Назад к входу' : 'Back to login'}</span>
            </Link>
            
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30">
                <Mail className="w-6 h-6 text-cyan-400" />
              </div>
              <CardTitle className="text-2xl text-gray-100">
                {language === 'ru' ? 'Восстановление пароля' : 'Password Recovery'}
              </CardTitle>
            </div>
          </CardHeader>

          <CardContent className="space-y-6">
            {success ? (
              <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4">
                <p className="text-green-400 text-center">
                  {language === 'ru' 
                    ? '✓ Код восстановления отправлен на ваш email!'
                    : '✓ Recovery code sent to your email!'}
                </p>
                <p className="text-gray-400 text-sm text-center mt-2">
                  {language === 'ru' 
                    ? 'Перенаправление...'
                    : 'Redirecting...'}
                </p>
              </div>
            ) : (
              <>
                <p className="text-gray-400">
                  {language === 'ru' 
                    ? 'Введите email, привязанный к вашему аккаунту. Мы отправим код для восстановления пароля.'
                    : 'Enter the email associated with your account. We will send you a password recovery code.'}
                </p>

                <form onSubmit={handleSubmit} className="space-y-4">
                  {error && (
                    <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3">
                      <p className="text-red-400 text-sm">{error}</p>
                    </div>
                  )}

                  <div className="space-y-2">
                    <label className="text-sm font-medium text-gray-300">
                      Email
                    </label>
                    <input
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="your@email.com"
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
                      ? (language === 'ru' ? 'Отправка...' : 'Sending...') 
                      : (language === 'ru' ? 'Отправить код' : 'Send Code')}
                  </button>
                </form>
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </>
  );
};

export default ForgotPasswordPage;
