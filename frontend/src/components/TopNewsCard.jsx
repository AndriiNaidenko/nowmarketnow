import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { TrendingUp, TrendingDown, Flame, Sparkles, Clock } from 'lucide-react';
import { useLanguage } from '@/i18n/LanguageContext';
import TimeAgo from './TimeAgo';

const TopNewsCard = ({ news, analysis }) => {
  const navigate = useNavigate();
  const { language, getLocalizedContent, t } = useLanguage();

  const title = getLocalizedContent(news, 'title');
  const tags = news[`tags_${language}`] || news.tags_en || news.tags_ru || news.coins || [];
  const isTwitterSource = news.source_type === 'tweet' || news.source_name?.toLowerCase().includes('twitter');

  const getSentimentIcon = (sentiment) => {
    if (!sentiment) return null;
    const sentimentLower = sentiment.toLowerCase();
    if (sentimentLower.includes('bull') || sentimentLower.includes('бычь')) {
      return <TrendingUp className="w-5 h-5 text-green-500" />;
    }
    if (sentimentLower.includes('bear') || sentimentLower.includes('медвеж')) {
      return <TrendingDown className="w-5 h-5 text-red-500" />;
    }
    return null;
  };

  const getImpactFires = (score) => {
    if (!score) return '';
    return '🔥'.repeat(score);
  };

  const briefDesc = analysis?.free_content ? 
    getLocalizedContent(analysis.free_content, 'brief_description') : '';

  const impactLevel = analysis?.free_content?.market_impact ?
    getLocalizedContent(analysis.free_content.market_impact, 'level') : '';

  const sentiment = analysis?.free_content?.market_impact ?
    getLocalizedContent(analysis.free_content.market_impact, 'sentiment') : '';

  return (
    <div
      onClick={() => navigate(`/news/${news.id}`)}
      className="top-news-card cursor-pointer group overflow-hidden"
      data-testid={`top-news-card-${news.id}`}
    >
      {news.image_url && (
        <div className="relative h-64 overflow-hidden">
          <img
            src={news.image_url}
            alt={title}
            className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-110"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#1a1a1f] via-transparent to-transparent" />
          
          {/* AI analysis ready badge */}
          {news.analyzed && analysis && (
            <div className="absolute top-4 left-4">
              <Badge className="bg-cyan-500/90 text-white text-xs px-2 py-1">
                <Sparkles className="w-3 h-3 mr-1" />
                {language === 'ru' ? 'AI-анализ готов' : 'AI analysis ready'}
              </Badge>
            </div>
          )}
          
          <div className="absolute top-4 right-4 flex items-center gap-2">
            {news.top_score !== undefined && news.top_score > 0 && (
              <div className={`px-4 py-2 rounded-full font-bold text-lg flex items-center gap-2 ${
                news.top_score >= 90 ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg shadow-purple-500/50' :
                news.top_score >= 75 ? 'bg-gradient-to-r from-yellow-400 to-orange-500 text-white shadow-lg shadow-yellow-500/50' :
                news.top_score >= 50 ? 'bg-gradient-to-r from-blue-400 to-cyan-500 text-white shadow-lg shadow-blue-500/50' :
                'bg-gradient-to-r from-gray-400 to-gray-500 text-white shadow-lg'
              }`}>
                <span className="text-2xl">⚡</span>
                <span>{Math.round(news.top_score)}</span>
              </div>
            )}
            {news.telegram_posted && news.top_score >= 75 && news.top_score < 90 && (
              <div className="px-3 py-2 rounded-full bg-blue-500/30 border border-blue-400 text-blue-300 text-sm font-semibold flex items-center gap-2">
                <span>📱</span>
                <span>{language === 'ru' ? 'В Telegram' : 'On Telegram'}</span>
              </div>
            )}
            {analysis?.free_content?.market_impact?.score && (
              <div className="bg-black/70 backdrop-blur-sm px-3 py-2 rounded-full flex items-center gap-2">
                <Flame className="w-5 h-5 text-orange-500" />
                <span className="text-lg font-bold">{getImpactFires(analysis.free_content.market_impact.score)}</span>
              </div>
            )}
          </div>
        </div>
      )}
      <div className="p-6 space-y-4">
        <div className="flex items-center gap-2 flex-wrap">
          {tags.slice(0, 4).map((coin, idx) => (
            <Badge key={idx} className="bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 text-sm px-3 py-1">
              {coin}
            </Badge>
          ))}
          {sentiment && (
            <Badge className="px-3 py-1 flex items-center gap-2">
              {getSentimentIcon(sentiment)}
              <span>{sentiment}</span>
            </Badge>
          )}
        </div>

        <h2 className="text-2xl font-bold text-gray-100 group-hover:text-cyan-400 transition-colors">
          {title}
        </h2>

        {briefDesc && (
          <p className="text-gray-300 leading-relaxed">
            {briefDesc}
          </p>
        )}

        <div className="flex items-center justify-between pt-4 border-t border-gray-700">
          <div className="flex items-center gap-3 flex-wrap">
            {isTwitterSource ? (
              <span className="source-twitter text-sm flex items-center gap-1">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
                </svg>
                {language === 'ru' ? 'Источник: Twitter' : 'Source: Twitter'}
              </span>
            ) : (
              <span className="text-sm text-gray-400">{news.source_name}</span>
            )}
            {news.published_at && (
              <span className="text-sm text-gray-400 flex items-center gap-1">
                <Clock className="w-4 h-4" />
                <TimeAgo date={news.published_at} />
              </span>
            )}
          </div>
          {impactLevel && (
            <Badge variant="outline" className="border-purple-500/30 text-purple-400">
              {t('newsDetail.marketImpact')}: {impactLevel}
            </Badge>
          )}
        </div>
      </div>
    </div>
  );
};

export default TopNewsCard;
