import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Loader2, Clock } from 'lucide-react';
import { Link } from 'react-router-dom';
import FilterBar from '@/components/FilterBar';
import TopNewsCard from '@/components/TopNewsCard';
import NewsCard from '@/components/NewsCard';
import AffiliateBlock from '@/components/AffiliateBlock';
import PremiumInsightsBanner from '@/components/PremiumInsightsBanner';
import TelegramChannelsBlock from '@/components/TelegramChannelsBlock';
import SEO from '@/components/SEO';
import { useLanguage } from '@/i18n/LanguageContext';
import { getUserId, setUserId } from '@/utils/api';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const NEWS_PER_PAGE = 12;

const HomePage = () => {
  const { language, t } = useLanguage();
  const [topNews, setTopNews] = useState([]);
  const [allNews, setAllNews] = useState([]);
  const [displayedNews, setDisplayedNews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState('all');
  const [showImportantOnly, setShowImportantOnly] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [refreshStatus, setRefreshStatus] = useState(null);

  // Load refresh status
  const loadRefreshStatus = async () => {
    try {
      const response = await axios.get(`${API}/news/refresh-status`);
      setRefreshStatus(response.data);
    } catch (error) {
      console.error('Error loading refresh status:', error);
    }
  };

  const loadTopNews = async () => {
    try {
      const response = await axios.get(`${API}/news/top?limit=3&lang=${language}`);
      setTopNews(response.data);
    } catch (error) {
      console.error('Error loading top news:', error);
    }
  };

  const loadAllNews = async (filter = 'all') => {
    try {
      // Load only 50 news instead of 100 to reduce initial load time
      const url = filter === 'all' ? `${API}/news?limit=50&lang=${language}` : `${API}/news?limit=50&tag=${filter}&lang=${language}`;
      const response = await axios.get(url);
      setAllNews(response.data);
      
      // Don't load analyses on homepage - they'll be loaded on detail page
      // This significantly improves performance
    } catch (error) {
      console.error('Error loading news:', error);
    }
  };

  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      await loadTopNews();
      await loadAllNews(activeFilter);
      await loadRefreshStatus();
      setLoading(false);
    };
    loadData();
  }, [language]);

  useEffect(() => {
    loadAllNews(activeFilter);
  }, [activeFilter]);

  // Initialize user_id on first visit
  useEffect(() => {
    let userId = getUserId();
    if (!userId) {
      // Generate simple UUID
      userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
      setUserId(userId);
      console.log('Created new user_id:', userId);
    }
  }, []);

  // Filter and group news
  useEffect(() => {
    let filtered = [...allNews];
    
    // Filter by importance if enabled - use top_score from news instead of analysis
    if (showImportantOnly) {
      filtered = filtered.filter(news => {
        // Show news with high top_score (50+) - important news
        // top_score scale: 0-100
        // 75-89: Telegram posts, 90+: Premium Insights
        return news.top_score >= 50 && news.analyzed === true;
      });
    }
    
    // Filter by last 3 days for homepage
    const threeDaysAgo = new Date();
    threeDaysAgo.setDate(threeDaysAgo.getDate() - 3);
    filtered = filtered.filter(news => {
      const newsDate = new Date(news.created_at);
      return newsDate >= threeDaysAgo;
    });
    
    setDisplayedNews(filtered);
    setCurrentPage(1);
  }, [allNews, showImportantOnly]);

  // Group news by date
  const groupNewsByDate = (newsList) => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    const weekStart = new Date(today);
    weekStart.setDate(weekStart.getDate() - 7);

    const groups = {
      today: [],
      yesterday: [],
      earlierThisWeek: []
    };

    newsList.forEach(news => {
      const newsDate = new Date(news.created_at);
      newsDate.setHours(0, 0, 0, 0);

      if (newsDate.getTime() === today.getTime()) {
        groups.today.push(news);
      } else if (newsDate.getTime() === yesterday.getTime()) {
        groups.yesterday.push(news);
      } else if (newsDate >= weekStart) {
        groups.earlierThisWeek.push(news);
      }
    });

    return groups;
  };

  const formatLastUpdate = (isoString) => {
    if (!isoString) return t('common.loading');
    const date = new Date(isoString);
    return date.toLocaleTimeString(language === 'ru' ? 'ru-RU' : 'en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-4">
          <Loader2 className="w-12 h-12 animate-spin text-cyan-400 mx-auto" />
          <p className="text-gray-400">{t('common.loading')}</p>
        </div>
      </div>
    );
  }

  const paginatedNews = displayedNews.slice(0, currentPage * NEWS_PER_PAGE);
  const hasMoreNews = displayedNews.length > currentPage * NEWS_PER_PAGE;
  const groupedNews = groupNewsByDate(paginatedNews);

  const scrollToTopNews = () => {
    document.getElementById('top-news-section')?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToAllNews = () => {
    document.getElementById('all-news-section')?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <div className="space-y-8 pb-12">
      {/* SEO Meta Tags */}
      <SEO 
        title={t('seo.homeTitle')}
        description={t('seo.homeDescription')}
        url="/"
      />

      {/* Hero Section with CTA */}
      <div className="relative overflow-hidden">
        {/* Background gradient */}
        <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/5 via-purple-500/5 to-pink-500/5" />
        
        <div className="container mx-auto px-4 py-16 md:py-24 relative">
          <div className="max-w-4xl mx-auto text-center space-y-8">
            {/* Main heading */}
            <div className="space-y-4">
              <h1 className="text-4xl md:text-6xl font-bold text-gray-100 leading-tight">
                <span className="bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
                  {t('home.title')}
                </span>
              </h1>
              <p className="text-xl md:text-2xl text-gray-300">
                {t('home.subtitle')}
              </p>
              <p className="text-base text-gray-400 max-w-2xl mx-auto">
                {language === 'ru' 
                  ? '🤖 AI-анализ каждой новости • 📊 Топ-новости дня • 🔥 Самые важные события рынка'
                  : '🤖 AI analysis of every news • 📊 Top news of the day • 🔥 Most important market events'
                }
              </p>
            </div>

            {/* CTA Buttons */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Button
                onClick={scrollToAllNews}
                className="btn-neon px-8 py-6 text-lg w-full sm:w-auto group"
              >
                <span className="flex items-center gap-2">
                  🔥 {language === 'ru' ? 'Свежие новости' : 'Fresh News'}
                  <span className="group-hover:translate-x-1 transition-transform">→</span>
                </span>
              </Button>
              <Button
                onClick={scrollToTopNews}
                className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white px-8 py-6 text-lg w-full sm:w-auto group border-0"
              >
                <span className="flex items-center gap-2">
                  ⭐ {language === 'ru' ? 'Топ новости' : 'Top News'}
                  <span className="group-hover:translate-x-1 transition-transform">→</span>
                </span>
              </Button>
            </div>

            {/* Stats */}
            <div className="flex flex-wrap items-center justify-center gap-8 pt-8">
              <div className="text-center">
                <div className="text-3xl font-bold text-cyan-400">24/7</div>
                <div className="text-sm text-gray-400">{language === 'ru' ? 'Обновления' : 'Updates'}</div>
              </div>
              <div className="h-12 w-px bg-gray-700" />
              <div className="text-center">
                <div className="text-3xl font-bold text-purple-400">AI</div>
                <div className="text-sm text-gray-400">{language === 'ru' ? 'Анализ' : 'Analysis'}</div>
              </div>
              <div className="h-12 w-px bg-gray-700" />
              <div className="text-center">
                <div className="text-3xl font-bold text-pink-400">FREE</div>
                <div className="text-sm text-gray-400">{language === 'ru' ? 'Доступ' : 'Access'}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Auto-refresh status */}
      {refreshStatus && (
        <div className="container mx-auto px-4">
          <div className="flex items-center justify-center gap-2 text-sm text-gray-500">
            <Clock className="w-4 h-4" />
            <span>
              {t('home.lastUpdate')}: {formatLastUpdate(refreshStatus.last_refresh_at)} •{' '}
              {t('home.autoRefresh').replace('{minutes}', refreshStatus.refresh_interval_minutes)}
            </span>
          </div>
        </div>
      )}

      {/* Top News Section */}
      {topNews.length > 0 && (
        <div id="top-news-section" className="container mx-auto px-4 scroll-mt-4">
          <div className="flex items-center gap-3 mb-6">
            <div className="flex items-center gap-2">
              <span className="text-3xl">⭐</span>
              <h2 className="text-3xl font-bold text-gray-100">{t('home.topNews')}</h2>
            </div>
            <div className="h-px flex-1 bg-gradient-to-r from-purple-500 to-transparent" />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {topNews.map((news) => (
              <TopNewsCard key={news.id} news={news} rank={topNews.indexOf(news) + 1} />
            ))}
          </div>
        </div>
      )}

      {/* Filter Bar */}
      <FilterBar activeFilter={activeFilter} onFilterChange={setActiveFilter} />

      {/* Telegram Channels Block */}
      <TelegramChannelsBlock />

      {/* Premium Insights Banner - Click to view page */}
      <PremiumInsightsBanner />

      {/* Affiliate Banner */}
      <AffiliateBlock variant="banner" />

      {/* All news section */}
      <div id="all-news-section" className="container mx-auto px-4 scroll-mt-4">
        <div className="flex items-center justify-between gap-2 mb-6">
          <div className="flex items-center gap-2">
            <h2 className="text-2xl font-bold text-gray-100">📰 {t('home.allNews')}</h2>
            <div className="h-px flex-1 bg-gradient-to-r from-purple-500 to-transparent" />
          </div>
          
          {/* Important filter toggle */}
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={showImportantOnly}
              onChange={(e) => setShowImportantOnly(e.target.checked)}
              className="w-4 h-4 rounded border-gray-700 bg-gray-800 text-cyan-500 focus:ring-cyan-500 focus:ring-offset-gray-900"
            />
            <span className="text-sm text-gray-400">{t('home.showImportantOnly')}</span>
          </label>
        </div>
        
        {displayedNews.length === 0 ? (
          <div className="text-center py-12 text-gray-400">
            <p>{t('home.noNews')}</p>
            <p className="text-sm text-gray-500 mt-2">{t('home.autoRefresh').replace('{minutes}', '10')}</p>
          </div>
        ) : (
          <div className="space-y-12">
            {/* Today */}
            {groupedNews.today.length > 0 && (
              <div>
                <h3 className="text-xl font-semibold text-gray-200 mb-4 flex items-center gap-2">
                  <span className="text-cyan-400">•</span>
                  {t('home.today')}
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {groupedNews.today.map((news) => (
                    <NewsCard key={news.id} news={news} />
                  ))}
                </div>
              </div>
            )}
            
            {/* Yesterday */}
            {groupedNews.yesterday.length > 0 && (
              <div>
                <h3 className="text-xl font-semibold text-gray-200 mb-4 flex items-center gap-2">
                  <span className="text-purple-400">•</span>
                  {t('home.yesterday')}
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {groupedNews.yesterday.map((news) => (
                    <NewsCard key={news.id} news={news} />
                  ))}
                </div>
              </div>
            )}
            
            {/* Earlier this week */}
            {groupedNews.earlierThisWeek.length > 0 && (
              <div>
                <h3 className="text-xl font-semibold text-gray-200 mb-4 flex items-center gap-2">
                  <span className="text-pink-400">•</span>
                  {t('home.earlierThisWeek')}
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {groupedNews.earlierThisWeek.map((news) => (
                    <NewsCard key={news.id} news={news} />
                  ))}
                </div>
              </div>
            )}
            
            {/* Load more button */}
            {hasMoreNews && (
              <div className="flex justify-center mt-8">
                <Button
                  onClick={() => setCurrentPage(prev => prev + 1)}
                  className="btn-neon px-8 py-6"
                >
                  {t('home.loadMore')}
                </Button>
              </div>
            )}
            
            {/* Archive link */}
            <div className="text-center mt-8">
              <Link 
                to="/archive" 
                className="text-cyan-400 hover:text-cyan-300 text-sm underline"
              >
                {t('home.viewArchive')}
              </Link>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default HomePage;
