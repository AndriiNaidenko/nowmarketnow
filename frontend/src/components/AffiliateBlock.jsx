import React from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { TrendingUp, ExternalLink } from 'lucide-react';
import { useLanguage } from '@/i18n/LanguageContext';

const BINANCE_URL = 'https://www.binance.com/referral/earn-together/refer2earn-usdc/claim?hl=uk-UA&ref=GRO_28502_BN3HL&utm_source=default&utm_medium=app_share_link_telegram';
const BYBIT_URL = 'https://www.bybit.com/invite?ref=RQDG9E';

export const AffiliateBlock = ({ variant = 'banner' }) => {
  const { t } = useLanguage();

  if (variant === 'banner') {
    return (
      <div className="container mx-auto px-4 my-12">
        <Card className="bg-gradient-to-r from-cyan-900/20 via-purple-900/20 to-cyan-900/20 border-cyan-500/30 overflow-hidden">
          <CardContent className="p-8">
            <div className="flex flex-col md:flex-row items-center justify-between gap-6">
              <div className="flex items-start gap-4 flex-1">
                <div className="p-3 rounded-full bg-cyan-500/10 border border-cyan-500/30">
                  <TrendingUp className="w-6 h-6 text-cyan-400" />
                </div>
                <div>
                  <h3 className="text-xl font-bold text-gray-100 mb-2">
                    {t('affiliate.bannerTitle')}
                  </h3>
                  <p className="text-gray-400 text-sm">
                    {t('affiliate.bannerText')}
                  </p>
                </div>
              </div>
              
              <div className="flex flex-col sm:flex-row gap-3 w-full md:w-auto">
                <Button
                  onClick={() => window.open(BINANCE_URL, '_blank')}
                  className="bg-gradient-to-r from-yellow-500/80 to-yellow-600/80 hover:from-yellow-600 hover:to-yellow-700 text-white shadow-lg shadow-yellow-500/20 transition-all duration-300 gap-2"
                >
                  <ExternalLink className="w-4 h-4" />
                  {t('affiliate.binanceButton')}
                </Button>
                <Button
                  onClick={() => window.open(BYBIT_URL, '_blank')}
                  className="bg-gradient-to-r from-orange-500/80 to-red-600/80 hover:from-orange-600 hover:to-red-700 text-white shadow-lg shadow-orange-500/20 transition-all duration-300 gap-2"
                >
                  <ExternalLink className="w-4 h-4" />
                  {t('affiliate.bybitButton')}
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (variant === 'inline') {
    return (
      <div className="my-8 p-6 rounded-lg border border-gray-800/50 bg-gray-900/30">
        <p className="text-sm text-gray-400 text-center mb-4">
          {t('affiliate.newsBlockText')}{' '}
          <span className="text-gray-300 font-medium">{t('affiliate.newsBlockLinks')}</span>
        </p>
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Button
            onClick={() => window.open(BINANCE_URL, '_blank')}
            variant="outline"
            size="sm"
            className="border-yellow-500/30 text-yellow-400 hover:bg-yellow-500/10 gap-2"
          >
            <ExternalLink className="w-3 h-3" />
            {t('affiliate.binanceButton')}
          </Button>
          <Button
            onClick={() => window.open(BYBIT_URL, '_blank')}
            variant="outline"
            size="sm"
            className="border-orange-500/30 text-orange-400 hover:bg-orange-500/10 gap-2"
          >
            <ExternalLink className="w-3 h-3" />
            {t('affiliate.bybitButton')}
          </Button>
        </div>
      </div>
    );
  }

  return null;
};

export default AffiliateBlock;
