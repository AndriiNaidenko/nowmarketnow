import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { CheckCircle, Sparkles } from 'lucide-react';
import Cookies from 'js-cookie';
import { useLanguage } from '@/i18n/LanguageContext';

const PaymentSuccessPage = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [userId, setUserId] = useState(null);
  const { t } = useLanguage();

  useEffect(() => {
    const userIdParam = searchParams.get('user_id');
    if (userIdParam) {
      // Save user_id to cookie
      Cookies.set('user_id', userIdParam, { expires: 365 });
      setUserId(userIdParam);
    }
  }, [searchParams]);

  return (
    <div className="min-h-screen flex items-center justify-center py-12">
      <div className="container mx-auto px-4 max-w-2xl">
        <Card className="bg-gradient-to-br from-[#1a1a1f] to-[#252530] border-cyan-500/30">
          <CardContent className="py-16 text-center space-y-8">
            <div className="flex justify-center">
              <div className="relative">
                <div className="absolute inset-0 bg-green-400 opacity-30 blur-3xl animate-pulse" />
                <CheckCircle className="w-24 h-24 text-green-400 relative" />
              </div>
            </div>
            
            <div className="space-y-4">
              <h1 className="text-4xl font-bold text-gray-100">
                {t('paymentSuccess.title')}
              </h1>
              <p className="text-xl text-gray-300">
                {t('paymentSuccess.subtitle')}
              </p>
            </div>

            <div className="bg-cyan-500/10 border border-cyan-500/30 rounded-lg p-6 space-y-3">
              <div className="flex items-center justify-center gap-2 text-cyan-400">
                <Sparkles className="w-6 h-6" />
                <span className="font-semibold">{t('paymentSuccess.nowAvailable')}</span>
              </div>
              <ul className="text-gray-300 space-y-2">
                {t('paymentSuccess.features').map((feature, idx) => (
                  <li key={idx}>• {feature}</li>
                ))}
              </ul>
            </div>

            <div className="flex flex-col sm:flex-row gap-4 justify-center pt-4">
              <Button
                onClick={() => navigate('/')}
                className="btn-neon px-8 py-6 text-lg"
                data-testid="go-to-news-btn"
              >
                {t('paymentSuccess.goToNews')}
              </Button>
              <Button
                onClick={() => navigate('/premium')}
                variant="outline"
                className="border-cyan-500 text-cyan-400 hover:bg-cyan-500/10 px-8 py-6 text-lg"
              >
                {t('paymentSuccess.morePremium')}
              </Button>
            </div>

            <p className="text-sm text-gray-500 mt-8">
              {t('paymentSuccess.receiptSent')}
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default PaymentSuccessPage;
