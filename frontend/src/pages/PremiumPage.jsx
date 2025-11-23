import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Check, Sparkles, TrendingUp, BarChart3, Shield, Zap, Loader2, CreditCard, LogIn, Coins } from 'lucide-react';
import SEO from '@/components/SEO';
import { useLanguage } from '@/i18n/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';

const PremiumPage = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [showEmailVerifyModal, setShowEmailVerifyModal] = useState(false);
  const { t, language } = useLanguage();
  const { isAuthenticated, user } = useAuth();

  const handlePayment = async () => {
    // Check authentication
    if (!isAuthenticated) {
      setShowLoginModal(true);
      return;
    }

    // Check email verification
    if (!user?.email_verified) {
      setShowEmailVerifyModal(true);
      return;
    }

    setLoading(true);
    try {
      // Create crypto payment
      const token = localStorage.getItem('auth_token');
      const response = await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/payment/create-crypto`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        }
      });
      
      const result = await response.json();
      
      if (result.success) {
        // Redirect to crypto payment page
        navigate(`/crypto-payment/${result.payment_id}`);
      } else {
        alert(result.detail || t('common.error'));
      }
    } catch (error) {
      console.error('Payment error:', error);
      alert(t('common.error'));
    } finally {
      setLoading(false);
    }
  };

  const features = [
    {
      icon: <TrendingUp className="w-6 h-6" />,
      title: t('premium.deepAnalysis'),
      description: t('premium.deepAnalysisDesc'),
    },
    {
      icon: <BarChart3 className="w-6 h-6" />,
      title: t('premium.priceScenarios'),
      description: t('premium.priceScenariosDesc'),
    },
    {
      icon: <Zap className="w-6 h-6" />,
      title: t('premium.timeframes'),
      description: t('premium.timeframesDesc'),
    },
    {
      icon: <Shield className="w-6 h-6" />,
      title: t('premium.riskManagement'),
      description: t('premium.riskManagementDesc'),
    },
  ];

  // If user already has premium, show active status
  if (isAuthenticated && user?.is_premium) {
    const premiumUntil = user.premium_until ? new Date(user.premium_until).toLocaleDateString() : 'N/A';
    
    return (
      <div className="min-h-screen py-12">
        <SEO 
          title={t('seo.premiumTitle')}
          description={t('seo.premiumDescription')}
          url="/premium"
        />
        
        <div className="container mx-auto px-4 max-w-2xl">
          <Card className="bg-gradient-to-br from-purple-500/10 to-cyan-500/10 border-purple-500/30">
            <CardHeader>
              <CardTitle className="text-3xl text-center flex items-center justify-center gap-3">
                <Sparkles className="w-8 h-8 text-purple-400" />
                {language === 'ru' ? '✨ Premium Активен' : '✨ Premium Active'}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="text-center space-y-4">
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-green-500/20 text-green-400 rounded-full">
                  <Check className="w-5 h-5" />
                  <span className="font-semibold">
                    {language === 'ru' ? 'Ваша подписка активна' : 'Your subscription is active'}
                  </span>
                </div>
                
                <p className="text-gray-400">
                  {language === 'ru' ? 'Действует до:' : 'Valid until:'}{' '}
                  <span className="text-cyan-400 font-semibold">{premiumUntil}</span>
                </p>
              </div>
              
              <div className="border-t border-gray-800 pt-6">
                <h3 className="text-lg font-semibold mb-4 text-center">
                  {language === 'ru' ? '🎯 Ваши преимущества:' : '🎯 Your Benefits:'}
                </h3>
                <ul className="space-y-3">
                  <li className="flex items-start gap-3">
                    <Check className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-300">{t('premium.deepAnalysis')}</span>
                  </li>
                  <li className="flex items-start gap-3">
                    <Check className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-300">{t('premium.priceScenarios')}</span>
                  </li>
                  <li className="flex items-start gap-3">
                    <Check className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-300">{t('premium.timeframes')}</span>
                  </li>
                  <li className="flex items-start gap-3">
                    <Check className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-300">{t('premium.riskManagement')}</span>
                  </li>
                </ul>
              </div>
              
              <Button 
                onClick={() => navigate('/')} 
                className="w-full bg-gradient-to-r from-cyan-500 to-purple-500"
              >
                {language === 'ru' ? '🚀 Читать новости' : '🚀 Read News'}
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen py-12">
      {/* SEO Meta Tags */}
      <SEO 
        title={t('seo.premiumTitle')}
        description={t('seo.premiumDescription')}
        url="/premium"
      />
      
      <div className="container mx-auto px-4">
        {/* Hero section */}
        <div className="text-center max-w-3xl mx-auto mb-16 space-y-6">
          <Badge className="bg-gradient-to-r from-cyan-500/10 to-purple-500/10 text-purple-400 border border-purple-500/30 px-4 py-2 text-sm">
            <Sparkles className="w-4 h-4 mr-2 inline" />
            {t('premium.badge')}
          </Badge>
          <h1 className="text-5xl font-bold bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text text-transparent">
            {t('premium.title')}
          </h1>
          <p className="text-xl text-gray-400">
            {t('premium.subtitle')}
          </p>
        </div>

        {/* Features grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-16">
          {features.map((feature, idx) => (
            <Card key={idx} className="bg-[#1a1a1f] border-gray-800 hover:border-cyan-500 transition-all">
              <CardContent className="p-6 space-y-3">
                <div className="w-12 h-12 rounded-full bg-gradient-to-br from-cyan-500/10 to-purple-500/10 flex items-center justify-center text-cyan-400">
                  {feature.icon}
                </div>
                <h3 className="text-lg font-semibold text-gray-100">{feature.title}</h3>
                <p className="text-sm text-gray-400">{feature.description}</p>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Pricing Card */}
        <div className="max-w-2xl mx-auto mb-16">
          <Card className="relative overflow-hidden border-2 border-cyan-500 bg-gradient-to-br from-[#1a1a1f] to-[#252530]">
            <div className="absolute top-0 right-0 bg-gradient-to-r from-cyan-500 to-purple-500 text-white text-xs font-bold px-4 py-1 rounded-bl-lg">
              {t('premium.popular')}
            </div>
            <CardHeader className="text-center pt-12">
              <div className="space-y-2">
                <CardTitle className="text-3xl text-gray-100">{t('premium.subscriptionTitle')}</CardTitle>
                <div className="flex items-baseline justify-center gap-2 mt-4">
                  <span className="text-6xl font-bold bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text text-transparent">
                    {t('premium.price')}
                  </span>
                  <span className="text-gray-400 text-xl">{t('premium.period')}</span>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-8 px-8 pb-12">
              <ul className="space-y-4">
                {t('premium.features').map((feature, idx) => (
                  <li key={idx} className="flex items-center gap-3 text-gray-300">
                    <Check className="w-5 h-5 text-cyan-400 flex-shrink-0" />
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>

              <Button
                onClick={handlePayment}
                disabled={loading}
                className="w-full btn-neon py-8 text-lg font-semibold gap-3"
                data-testid="payment-btn"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-6 h-6 animate-spin" />
                    {t('common.loading')}
                  </>
                ) : (
                  <>
                    <Coins className="w-6 h-6" />
                    Pay with Crypto (USDT)
                  </>
                )}
              </Button>

              <p className="text-center text-sm text-gray-500">
                💎 Pay with USDT (TRC-20)<br />
                Fast, secure, low fees
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Examples section */}
        <div className="max-w-4xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-8 text-gray-100">
            {t('premium.examples')}
          </h2>
          <Card className="bg-[#1a1a1f] border-gray-800">
            <CardContent className="p-8 space-y-6">
              <div>
                <h3 className="text-xl font-semibold text-cyan-400 mb-3">🔍 {t('premium.exampleContext')}</h3>
                <p className="text-gray-300 leading-relaxed">
                  {t('premium.exampleContextDesc')}
                </p>
              </div>
              <div>
                <h3 className="text-xl font-semibold text-cyan-400 mb-3">📊 {t('premium.exampleScenarios')}</h3>
                <p className="text-gray-300 leading-relaxed">
                  {t('premium.exampleScenariosDesc')}
                </p>
              </div>
              <div>
                <h3 className="text-xl font-semibold text-cyan-400 mb-3">⏱️ {t('premium.exampleTimeframes')}</h3>
                <p className="text-gray-300 leading-relaxed">
                  {t('premium.exampleTimeframesDesc')}
                </p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* CTA */}
        <div className="text-center space-y-4 mt-16">
          <p className="text-gray-400">{t('premium.questions')}</p>
          <a
            href="mailto:premium@rynoksejchas.ru"
            className="text-cyan-400 hover:text-cyan-300 transition-colors"
          >
            premium@rynoksejchas.ru
          </a>
        </div>
      </div>

      {/* Login Required Modal */}
      {showLoginModal && (
        <div 
          className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          onClick={() => setShowLoginModal(false)}
        >
          <div 
            className="bg-gray-900 border border-cyan-500/30 rounded-2xl p-8 max-w-md w-full"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="text-center">
              <div className="w-16 h-16 bg-gradient-to-br from-cyan-500 to-purple-500 rounded-full flex items-center justify-center mx-auto mb-4">
                <LogIn className="w-8 h-8 text-white" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-3">
                {language === 'ru' ? 'Требуется авторизация' : 'Login Required'}
              </h3>
              <p className="text-gray-400 mb-6">
                {language === 'ru' 
                  ? 'Для покупки Premium необходимо войти в аккаунт или зарегистрироваться'
                  : 'To purchase Premium, you need to log in or create an account'}
              </p>
              <div className="space-y-3">
                <button
                  onClick={() => {
                    setShowLoginModal(false);
                    navigate('/login', { state: { from: { pathname: '/premium' } } });
                  }}
                  className="w-full px-6 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 text-white font-semibold rounded-lg hover:shadow-xl hover:shadow-cyan-500/50 transition-all"
                >
                  {language === 'ru' ? 'Войти' : 'Login'}
                </button>
                <button
                  onClick={() => {
                    setShowLoginModal(false);
                    navigate('/register', { state: { from: { pathname: '/premium' } } });
                  }}
                  className="w-full px-6 py-3 bg-gray-800 text-gray-300 font-semibold rounded-lg hover:bg-gray-700 transition-all"
                >
                  {language === 'ru' ? 'Регистрация' : 'Sign Up'}
                </button>
                <button
                  onClick={() => setShowLoginModal(false)}
                  className="w-full px-6 py-3 text-gray-400 hover:text-gray-300 transition-all"
                >
                  {language === 'ru' ? 'Отмена' : 'Cancel'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Email Verification Required Modal */}
      {showEmailVerifyModal && (
        <div 
          className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          onClick={() => setShowEmailVerifyModal(false)}
        >
          <div 
            className="bg-gray-900 border border-cyan-500/30 rounded-2xl p-8 max-w-md w-full"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="text-center">
              <div className="w-16 h-16 bg-gradient-to-br from-yellow-500 to-orange-500 rounded-full flex items-center justify-center mx-auto mb-4">
                <Shield className="w-8 h-8 text-white" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-3">
                {language === 'ru' ? 'Подтвердите email' : 'Verify Email'}
              </h3>
              <p className="text-gray-400 mb-6">
                {language === 'ru' 
                  ? 'Перед покупкой Premium необходимо подтвердить ваш email адрес. Проверьте почту и введите код подтверждения.'
                  : 'Before purchasing Premium, please verify your email address. Check your inbox and enter the verification code.'}
              </p>
              <div className="space-y-3">
                <button
                  onClick={() => {
                    setShowEmailVerifyModal(false);
                    navigate('/verify-email');
                  }}
                  className="w-full px-6 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 text-white font-semibold rounded-lg hover:shadow-xl hover:shadow-cyan-500/50 transition-all"
                >
                  {language === 'ru' ? 'Подтвердить email' : 'Verify Email'}
                </button>
                <button
                  onClick={() => setShowEmailVerifyModal(false)}
                  className="w-full px-6 py-3 bg-gray-800 text-gray-300 font-semibold rounded-lg hover:bg-gray-700 transition-all"
                >
                  {language === 'ru' ? 'Закрыть' : 'Close'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default PremiumPage;
