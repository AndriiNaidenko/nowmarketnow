import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Lock, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { useLanguage } from '@/i18n/LanguageContext';

const PremiumLock = () => {
  const navigate = useNavigate();
  const { t } = useLanguage();

  return (
    <Card className="premium-lock my-6">
      <CardContent className="py-12 text-center space-y-6">
        <div className="flex justify-center">
          <div className="relative">
            <Lock className="w-16 h-16 text-purple-400" />
            <div className="absolute inset-0 bg-purple-400 opacity-20 blur-xl animate-pulse" />
          </div>
        </div>
        
        <div className="space-y-2">
          <h3 className="text-2xl font-bold text-gray-100 flex items-center justify-center gap-2">
            <Sparkles className="w-6 h-6 text-purple-400" />
            {t('premiumLock.title')}
          </h3>
          <p className="text-gray-400 max-w-md mx-auto">
            {t('premiumLock.description')}
          </p>
        </div>

        <div className="space-y-3">
          <Button
            onClick={() => navigate('/premium')}
            className="btn-neon px-8 py-6 text-lg"
            data-testid="unlock-premium-btn"
          >
            <Lock className="w-5 h-5 mr-2" />
            {t('premiumLock.unlockButton')}
          </Button>
          <p className="text-xs text-gray-500">
            {t('premiumLock.fullAccess')}
          </p>
        </div>
      </CardContent>
    </Card>
  );
};

export default PremiumLock;