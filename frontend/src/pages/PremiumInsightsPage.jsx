import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Lock, Sparkles, TrendingUp, ArrowLeft } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../i18n/LanguageContext';
import SEO from '../components/SEO';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const PremiumInsightsPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { language, getLocalizedContent } = useLanguage();
  
  const [dailyTop, setDailyTop] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showPremiumModal, setShowPremiumModal] = useState(false);
  
  const isPremium = user && user.is_premium;

  useEffect(() => {
    loadDailyTop();
  }, []);

  const loadDailyTop = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/news/premium-insights?limit=6`);
      
      if (!response.ok) {
        throw new Error('Failed to load premium insights');
      }
      
      const data = await response.json();
      // Extract news from insights structure
      const newsItems = data.insights ? data.insights.map(item => item.news) : [];
      setDailyTop(newsItems);
      setLoading(false);
    } catch (error) {
      console.error('Error loading premium insights:', error);
      setLoading(false);
    }
  };

  const handleNewsClick = (newsId) => {
    if (!isPremium) {
      setShowPremiumModal(true);
    } else {
      navigate(`/news/${newsId}`);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0a0a0f] pt-20 flex items-center justify-center">
        <div className="text-cyan-400 text-lg">Загрузка...</div>
      </div>
    );
  }

  return (
    <>
      <SEO 
        title="Premium Insights | Market Now"
        description="Топ-6 самых важных новостей дня с AI-анализом"
      />
      
      <div className="min-h-screen bg-[#0a0a0f] pt-20 pb-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Back button */}
          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-2 text-gray-400 hover:text-cyan-400 transition-colors mb-6"
          >
            <ArrowLeft className="w-5 h-5" />
            <span>{language === 'ru' ? 'Назад к новостям' : 'Back to news'}</span>
          </button>
          
          {/* Header */}
          <div className="mb-8">
            <div className="flex items-center gap-3 mb-3">
              <span className="text-4xl">💎</span>
              <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-400">
                Premium Insights
              </h1>
            </div>
            
            <p className="text-gray-400 text-lg mb-3">
              {language === 'ru' 
                ? 'Топ-6 самых важных новостей за сегодня с глубокой AI-аналитикой'
                : 'Top-6 most important news for today with deep AI analytics'}
            </p>
            
            <div className="flex items-center gap-3">
              <span className="px-3 py-1 bg-yellow-500/20 text-yellow-400 text-sm rounded-full border border-yellow-500/30">
                👑 Premium Only
              </span>
              <span className="text-gray-500 text-sm">
                • {language === 'ru' ? 'Обновляется каждые 6 часов' : 'Updated every 6 hours'}
              </span>
            </div>
          </div>

          {/* News Grid */}
          {dailyTop.length === 0 ? (
            <div className="text-center py-12 text-gray-400">
              {language === 'ru' ? 'Нет данных' : 'No data'}
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
              {dailyTop.map((news, index) => {
                const title = getLocalizedContent(news, 'title');
                const tags = news[`tags_${language}`] || news.tags_en || news.tags_ru || [];
                
                return (
                  <div
                    key={news.id}
                    onClick={() => handleNewsClick(news.id)}
                    className={`relative bg-gradient-to-br from-gray-900 to-gray-800 rounded-xl border ${
                      isPremium 
                        ? 'border-cyan-500/30 hover:border-cyan-500/60 cursor-pointer'
                        : 'border-gray-700 cursor-not-allowed'
                    } p-6 transition-all duration-300 hover:shadow-xl hover:shadow-cyan-500/10 group overflow-hidden`}
                  >
                    {/* Background glow */}
                    <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/5 to-purple-500/5 opacity-0 group-hover:opacity-100 transition-opacity" />
                    
                    {/* Top number badge */}
                    <div className={`absolute -top-3 -left-3 w-12 h-12 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-xl z-10 ${
                      index === 0 ? 'bg-gradient-to-br from-yellow-400 to-yellow-600' :
                      index === 1 ? 'bg-gradient-to-br from-gray-300 to-gray-400' :
                      index === 2 ? 'bg-gradient-to-br from-amber-600 to-amber-800' :
                      'bg-gradient-to-br from-cyan-500 to-blue-500'
                    }`}>
                      {index < 3 ? (index === 0 ? '🥇' : index === 1 ? '🥈' : '🥉') : `#${index + 1}`}
                    </div>

                    {/* Lock/Unlock indicator */}
                    <div className="absolute top-3 right-3 z-10">
                      {isPremium ? (
                        <div className="p-2 rounded-full bg-green-500/20 backdrop-blur-sm border border-green-500/30">
                          <Sparkles className="w-4 h-4 text-green-400" />
                        </div>
                      ) : (
                        <div className="p-2 rounded-full bg-gray-900/80 backdrop-blur-sm border border-cyan-500/30">
                          <Lock className="w-5 h-5 text-cyan-400" />
                        </div>
                      )}
                    </div>

                    {/* Content */}
                    <div className="relative space-y-4 mt-4">
                      {/* Tags */}
                      {tags.length > 0 && (
                        <div className="flex items-center gap-2 flex-wrap">
                          {tags.slice(0, 2).map((tag, idx) => (
                            <span key={idx} className="text-xs px-2 py-1 bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 rounded">
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Title */}
                      <h3 className={`text-lg font-semibold line-clamp-3 ${
                        isPremium ? 'text-gray-100 group-hover:text-cyan-400' : 'text-gray-300'
                      } transition-colors`}>
                        {title}
                      </h3>

                      {/* Top Score */}
                      <div className="flex items-center gap-2 text-sm">
                        <TrendingUp className="w-4 h-4 text-yellow-400" />
                        <span className="text-gray-400">
                          {language === 'ru' ? 'AI Score:' : 'AI Score:'} 
                        </span>
                        <span className="text-yellow-400 font-bold">{news.top_score}</span>
                      </div>

                      {/* Source and premium status */}
                      <div className="flex items-center justify-between pt-4 border-t border-gray-700">
                        <span className="text-xs text-gray-500 truncate">{news.source_name}</span>
                        {!isPremium && (
                          <span className="text-xs px-2 py-1 bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 rounded flex items-center gap-1">
                            <Lock className="w-3 h-3" />
                            Premium
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Blur overlay for non-premium */}
                    {!isPremium && (
                      <div className="absolute inset-0 bg-gradient-to-t from-gray-900 via-gray-900/50 to-transparent backdrop-blur-[2px] flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                        <div className="text-center p-4">
                          <Lock className="w-8 h-8 text-cyan-400 mx-auto mb-2" />
                          <p className="text-sm text-cyan-400 font-medium">
                            {language === 'ru' ? 'Нужен Premium' : 'Premium Required'}
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {/* CTA for non-premium users */}
          {!isPremium && (
            <div className="bg-gradient-to-r from-cyan-500/10 to-purple-500/10 border border-cyan-500/30 rounded-xl p-8 text-center">
              <div className="mb-4">
                <Sparkles className="w-12 h-12 text-cyan-400 mx-auto mb-3" />
                <h3 className="text-2xl font-bold text-white mb-2">
                  {language === 'ru' ? 'Разблокируйте премиум-инсайты' : 'Unlock Premium Insights'}
                </h3>
                <p className="text-gray-400">
                  {language === 'ru' 
                    ? 'Получите доступ к глубокой AI-аналитике и эксклюзивным инсайтам'
                    : 'Get access to deep AI analytics and exclusive insights'}
                </p>
              </div>
              <button
                onClick={() => navigate('/premium')}
                className="px-8 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 text-white font-semibold rounded-lg hover:shadow-xl hover:shadow-cyan-500/50 transition-all"
              >
                {language === 'ru' ? '🚀 Получить Premium' : '🚀 Get Premium'}
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Premium Required Modal */}
      {showPremiumModal && (
        <div 
          className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          onClick={() => setShowPremiumModal(false)}
        >
          <div 
            className="bg-gray-900 border border-cyan-500/30 rounded-2xl p-8 max-w-md w-full"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="text-center">
              <div className="w-16 h-16 bg-gradient-to-br from-cyan-500 to-purple-500 rounded-full flex items-center justify-center mx-auto mb-4">
                <Lock className="w-8 h-8 text-white" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-3">
                {language === 'ru' ? 'Нужна Premium подписка' : 'Premium Subscription Required'}
              </h3>
              <p className="text-gray-400 mb-6">
                {language === 'ru' 
                  ? 'Эта новость доступна только для Premium подписчиков. Получите доступ ко всем эксклюзивным материалам и AI-аналитике.'
                  : 'This news is available only for Premium subscribers. Get access to all exclusive content and AI analytics.'}
              </p>
              <div className="space-y-3">
                <button
                  onClick={() => {
                    setShowPremiumModal(false);
                    navigate('/premium');
                  }}
                  className="w-full px-6 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 text-white font-semibold rounded-lg hover:shadow-xl hover:shadow-cyan-500/50 transition-all"
                >
                  {language === 'ru' ? '🚀 Оформить Premium' : '🚀 Get Premium'}
                </button>
                <button
                  onClick={() => setShowPremiumModal(false)}
                  className="w-full px-6 py-3 bg-gray-800 text-gray-300 font-semibold rounded-lg hover:bg-gray-700 transition-all"
                >
                  {language === 'ru' ? 'Закрыть' : 'Close'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export default PremiumInsightsPage;
