import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { Lock, TrendingUp, TrendingDown, Sparkles, AlertTriangle } from 'lucide-react';
import { useLanguage } from '@/i18n/LanguageContext';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const PremiumInsightsBlock = () => {
  const navigate = useNavigate();
  const { language, getLocalizedContent, t } = useLanguage();
  const [insights, setInsights] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isPremium, setIsPremium] = useState(false);

  useEffect(() => {
    loadPremiumInsights();
    checkPremiumStatus();
  }, [language]);

  const loadPremiumInsights = async () => {
    try {
      const response = await axios.get(`${API}/news/premium-insights?limit=3`);
      setInsights(response.data.insights || []);
      setLoading(false);
    } catch (error) {
      console.error('Error loading premium insights:', error);
      setLoading(false);
    }
  };

  const checkPremiumStatus = async () => {
    try {
      const response = await axios.get(`${API}/user/status`, { withCredentials: true });
      setIsPremium(response.data.is_premium || false);
    } catch (error) {
      console.error('Error checking premium status:', error);
    }
  };

  const getSentimentIcon = (sentiment) => {
    if (!sentiment) return null;
    const sentimentLower = sentiment.toLowerCase();
    if (sentimentLower.includes('bull') || sentimentLower.includes('бычь')) {
      return <TrendingUp className="w-4 h-4 text-green-500" />;
    }
    if (sentimentLower.includes('bear') || sentimentLower.includes('медвеж')) {
      return <TrendingDown className="w-4 h-4 text-red-500" />;
    }
    return null;
  };

  const getImpactColor = (level) => {
    if (!level) return 'text-gray-400';
    const levelLower = level.toLowerCase();
    if (levelLower.includes('strong') || levelLower.includes('сильн')) {
      return 'text-red-500';
    }
    if (levelLower.includes('medium') || levelLower.includes('средн')) {
      return 'text-yellow-500';
    }
    return 'text-green-500';
  };

  const getRiskBadge = (risk) => {
    if (!risk) return null;
    const riskLower = risk.toLowerCase();
    const isHigh = riskLower === 'high';
    const isMedium = riskLower === 'medium';
    const color = isHigh ? 'text-red-400 border-red-500/30 bg-red-500/10' : 
                   isMedium ? 'text-yellow-400 border-yellow-500/30 bg-yellow-500/10' : 
                   'text-green-400 border-green-500/30 bg-green-500/10';
    
    return (
      <Badge className={`${color} px-2 py-1 text-xs flex items-center gap-1`}>
        <AlertTriangle className="w-3 h-3" />
        {language === 'ru' ? `Риск: ${risk === 'high' ? 'высокий' : risk === 'medium' ? 'средний' : 'низкий'}` : `Risk: ${risk}`}
      </Badge>
    );
  };

  if (loading) {
    return (
      <div className="container mx-auto px-4">
        <div className="premium-insights-container">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-800 rounded w-48 mb-6"></div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {[1, 2, 3].map(i => (
                <div key={i} className="h-64 bg-gray-800 rounded"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!insights || insights.length === 0) {
    return null;
  }

  return (
    <div className="container mx-auto px-4">
      <div className="premium-insights-container">
        {/* Header */}
        <div className="flex items-center gap-3 mb-6">
          <div className="flex items-center gap-2">
            <span className="text-2xl">💎</span>
            <h2 className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-purple-400">
              {language === 'ru' ? 'Премиум-инсайты' : 'Premium insights'}
            </h2>
          </div>
          {isPremium && (
            <Badge className="premium-badge px-3 py-1">
              <Sparkles className="w-3 h-3 mr-1" />
              {language === 'ru' ? 'Подписчик' : 'Subscriber'}
            </Badge>
          )}
          <div className="h-px flex-1 bg-gradient-to-r from-cyan-500 via-purple-500 to-transparent" />
        </div>

        {/* Subtitle */}
        <p className="text-gray-400 text-sm mb-6">
          {language === 'ru' 
            ? 'Топ-3 самые критичные новости за последние 24 часа с эксклюзивной AI-аналитикой'
            : 'Top 3 most critical news from the last 24 hours with exclusive AI analytics'}
        </p>

        {/* Insights Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {insights.map((insight, index) => {
            const news = insight.news;
            const preview = insight.analysis_preview;
            const title = getLocalizedContent(news, 'title');
            const tags = news[`tags_${language}`] || news.tags_en || news.tags_ru || [];

            return (
              <div
                key={news.id}
                onClick={() => navigate(`/news/${news.id}`)}
                className="premium-insight-card cursor-pointer group"
              >
                {/* Card Number Badge */}
                <div className="absolute -top-3 -left-3 w-10 h-10 rounded-full bg-gradient-to-br from-cyan-500 to-purple-500 flex items-center justify-center text-white font-bold text-lg shadow-lg z-10">
                  {index + 1}
                </div>

                {/* Lock icon for non-premium users */}
                {!isPremium && (
                  <div className="absolute top-3 right-3 z-10">
                    <div className="p-2 rounded-full bg-gray-900/80 backdrop-blur-sm border border-cyan-500/30">
                      <Lock className="w-4 h-4 text-cyan-400" />
                    </div>
                  </div>
                )}

                {/* Content */}
                <div className="space-y-3">
                  {/* Tags and badges */}
                  <div className="flex items-center gap-2 flex-wrap">
                    {tags.slice(0, 2).map((tag, idx) => (
                      <Badge key={idx} className="bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 text-xs px-2 py-1">
                        {tag}
                      </Badge>
                    ))}
                    {preview && (
                      <>
                        {getSentimentIcon(preview.sentiment) && (
                          <div className="flex items-center gap-1">
                            {getSentimentIcon(preview.sentiment)}
                          </div>
                        )}
                        {getRiskBadge(preview.market_risk)}
                      </>
                    )}
                  </div>

                  {/* Title */}
                  <h3 className="text-base font-semibold text-gray-100 line-clamp-2 group-hover:text-cyan-400 transition-colors">
                    {title}
                  </h3>

                  {/* AI Analysis Preview */}
                  {preview && (
                    <div className="space-y-2">
                      {/* Brief */}
                      <p className="text-sm text-gray-400 line-clamp-2">
                        {preview.brief || (language === 'ru' ? 'Анализ доступен...' : 'Analysis available...')}
                      </p>

                      {/* Stats */}
                      <div className="flex items-center gap-3 text-xs">
                        {preview.impact_level && (
                          <div className="flex items-center gap-1">
                            <span className="text-gray-500">{language === 'ru' ? 'Влияние:' : 'Impact:'}</span>
                            <span className={`font-semibold ${getImpactColor(preview.impact_level)}`}>
                              {preview.impact_level}
                            </span>
                          </div>
                        )}
                        {preview.probability_growth !== null && preview.probability_growth !== undefined && (
                          <div className="flex items-center gap-1">
                            <TrendingUp className="w-3 h-3 text-green-500" />
                            <span className="text-gray-400">{preview.probability_growth}%</span>
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Source and Premium indicator */}
                  <div className="flex items-center justify-between pt-3 border-t border-gray-800">
                    <span className="text-xs text-gray-500 line-clamp-1">{news.source_name}</span>
                    {!isPremium ? (
                      <Badge className="bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 text-xs px-2 py-1">
                        <Lock className="w-3 h-3 mr-1" />
                        Premium
                      </Badge>
                    ) : (
                      <Badge className="premium-badge text-xs px-2 py-1">
                        <Sparkles className="w-3 h-3 mr-1" />
                        {language === 'ru' ? 'Открыто' : 'Unlocked'}
                      </Badge>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Upgrade CTA for non-premium */}
        {!isPremium && (
          <div className="mt-6 text-center">
            <button
              onClick={() => navigate('/premium')}
              className="btn-neon px-6 py-3 text-sm"
            >
              {language === 'ru' ? '🚀 Получить полный доступ' : '🚀 Get full access'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default PremiumInsightsBlock;
