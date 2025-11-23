import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { Sparkles, TrendingUp, TrendingDown, Flame, Clock } from 'lucide-react';
import { useLanguage } from '@/i18n/LanguageContext';
import TimeAgo from './TimeAgo';

const NewsCard = ({ news, analysis }) => {
  const navigate = useNavigate();
  const { language, getLocalizedContent, t } = useLanguage();

  // Get localized content
  const title = getLocalizedContent(news, 'title');
  const content = getLocalizedContent(news, 'content');
  const tags = news[`tags_${language}`] || news.tags_en || news.tags_ru || news.coins || [];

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

  const getSentimentBadge = (sentiment) => {
    if (!sentiment) return null;
    const sentimentLower = sentiment.toLowerCase();
    const isBullish = sentimentLower.includes('bull') || sentimentLower.includes('бычь');
    const isBearish = sentimentLower.includes('bear') || sentimentLower.includes('медвеж');
    const classes = isBullish ? 'badge-bullish' : isBearish ? 'badge-bearish' : 'badge-neutral';
    
    return (
      <Badge className={`${classes} px-2 py-1 text-xs flex items-center gap-1`}>
        {getSentimentIcon(sentiment)}
        {isBullish ? `🐂 ${t('impact.bullish')}` : isBearish ? `🐻 ${t('impact.bearish')}` : `➡️ ${t('impact.neutral')}`}
      </Badge>
    );
  };

  const getImpactFires = (score) => {
    if (!score) return '';
    return '🔥'.repeat(score);
  };

  const getImpactLevel = (score) => {
    if (!score) return null;
    if (score === 3) return { text: language === 'ru' ? 'высокое' : 'high', class: 'ai-impact-high' };
    if (score === 2) return { text: language === 'ru' ? 'среднее' : 'medium', class: 'ai-impact-medium' };
    return { text: language === 'ru' ? 'низкое' : 'low', class: 'ai-impact-low' };
  };

  const isTwitterSource = news.source_type === 'tweet' || news.source_name?.toLowerCase().includes('twitter');

  return (
    <div
      onClick={() => navigate(`/news/${news.id}`)}
      className="news-card cursor-pointer card-hover"
      data-testid={`news-card-${news.id}`}
    >
      {news.image_url && (
        <div className="relative h-48 overflow-hidden">
          <img
            src={news.image_url}
            alt={title}
            className="w-full h-full object-cover transition-transform duration-300 hover:scale-110"
          />
          {/* AI analysis ready badge */}
          {news.analyzed && analysis && (
            <div className="absolute top-2 right-2">
              <Badge className="bg-cyan-500/90 text-white text-xs px-2 py-1 flex items-center">
                <Sparkles className="w-3 h-3 mr-1" />
                {language === 'ru' ? 'AI-анализ готов' : 'AI analysis ready'}
              </Badge>
            </div>
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-[#1a1a1f] via-transparent to-transparent" />
        </div>
      )}
      <div className="p-4 space-y-3">
        <div className="flex items-center gap-2 flex-wrap">
          {tags.slice(0, 3).map((coin, idx) => (
            <Badge key={idx} variant="secondary" className="bg-gray-800 text-cyan-400 border border-gray-700 text-xs">
              {coin}
            </Badge>
          ))}
          {analysis && getSentimentBadge(
            getLocalizedContent(analysis.free_content?.market_impact || {}, 'sentiment')
          )}
          {analysis && (
            <Badge className="bg-gradient-to-r from-cyan-500/10 to-purple-500/10 text-cyan-400 border border-cyan-500/30 text-xs flex items-center gap-1">
              <Sparkles className="w-3 h-3" />
              {t('home.analyzed')}
            </Badge>
          )}
        </div>

        <h3 className="text-lg font-semibold text-gray-100 line-clamp-2 hover:text-cyan-400 transition-colors">
          {title}
        </h3>

        <p className="text-sm text-gray-400 line-clamp-3">
          {content ? content.substring(0, 150) + '...' : ''}
        </p>

        <div className="flex items-center justify-between pt-2 border-t border-gray-800">
          <div className="flex items-center gap-2 flex-wrap">
            {isTwitterSource && (
              <span className="source-twitter text-xs flex items-center gap-1">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
                </svg>
                {language === 'ru' ? 'Twitter' : 'Twitter'}
              </span>
            )}
            {!isTwitterSource && (
              <span className="text-xs text-gray-500 line-clamp-1">{news.source_name}</span>
            )}
            {news.published_at && (
              <span className="text-xs text-gray-500 flex items-center gap-1">
                <Clock className="w-3 h-3" />
                <TimeAgo date={news.published_at} />
              </span>
            )}
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {news.top_score !== undefined && news.top_score > 0 && (
              <div className={`flex items-center gap-1 px-2 py-1 rounded-lg font-bold text-sm ${
                news.top_score >= 90 ? 'bg-gradient-to-r from-purple-500 to-pink-500 text-white' :
                news.top_score >= 75 ? 'bg-gradient-to-r from-yellow-400 to-orange-500 text-white' :
                news.top_score >= 50 ? 'bg-gradient-to-r from-blue-400 to-cyan-500 text-white' :
                'bg-gradient-to-r from-gray-400 to-gray-500 text-white'
              }`}>
                <span>⚡</span>
                <span>{Math.round(news.top_score)}</span>
              </div>
            )}
            {news.telegram_posted && news.top_score >= 75 && news.top_score < 90 && (
              <div className="flex items-center gap-1 px-2 py-1 rounded-lg bg-blue-500/20 border border-blue-500/50 text-blue-400 text-xs font-medium">
                <span>📱</span>
                <span>{language === 'ru' ? 'В Telegram' : 'On Telegram'}</span>
              </div>
            )}
            {analysis?.free_content?.market_impact?.score && (
              <>
                <span className={`ai-impact-badge ${getImpactLevel(analysis.free_content.market_impact.score)?.class}`}>
                  <Flame className="w-3 h-3" />
                  {language === 'ru' ? 'Влияние' : 'Impact'}: {getImpactLevel(analysis.free_content.market_impact.score)?.text}
                </span>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default NewsCard;
