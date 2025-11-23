import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Loader2, ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';
import NewsCard from '@/components/NewsCard';
import SEO from '@/components/SEO';
import { useLanguage } from '@/i18n/LanguageContext';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const NEWS_PER_PAGE = 24;

const ArchivePage = () => {
  const { language, t } = useLanguage();
  const [allNews, setAllNews] = useState([]);
  const [displayedNews, setDisplayedNews] = useState([]);
  const [analyses, setAnalyses] = useState({});
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [selectedCoin, setSelectedCoin] = useState('all');

  const loadAllNews = async () => {
    try {
      const response = await axios.get(`${API}/news?limit=500&lang=${language}`);
      const newsData = response.data;
      setAllNews(newsData);
      
      // Load analyses
      for (const news of newsData.slice(0, 50)) {
        if (news.analyzed) {
          try {
            const analysisResp = await axios.get(`${API}/news/${news.id}/analysis?lang=${language}`);
            setAnalyses(prev => ({ ...prev, [news.id]: analysisResp.data }));
          } catch (err) {
            console.error('Error loading analysis:', err);
          }
        }
      }
    } catch (error) {
      console.error('Error loading news:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAllNews();
  }, [language]);

  useEffect(() => {
    let filtered = [...allNews];
    
    // Filter by coin
    if (selectedCoin !== 'all') {
      filtered = filtered.filter(news => 
        news.coins && news.coins.includes(selectedCoin)
      );
    }
    
    setDisplayedNews(filtered);
    setCurrentPage(1);
  }, [allNews, selectedCoin]);

  const coins = ['all', 'BTC', 'ETH', 'SOL', 'XRP', 'DEFI'];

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

  return (
    <div className="space-y-8 pb-12">
      {/* SEO Meta Tags */}
      <SEO 
        title={`${t('archive.title')} — ${t('seo.homeTitle')}`}
        description={t('archive.subtitle')}
        url="/archive"
      />
      
      <div className="container mx-auto px-4 pt-6">
        <Link 
          to="/" 
          className="inline-flex items-center gap-2 text-cyan-400 hover:text-cyan-300 mb-6 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          {t('newsDetail.backToNews')}
        </Link>

        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-100">{t('archive.title')}</h1>
          <p className="text-gray-400 mt-1">{t('archive.subtitle')}</p>
        </div>

        {/* Coin filter */}
        <div className="mb-6">
          <h3 className="text-sm text-gray-400 mb-3">{t('archive.filterByCoin')}:</h3>
          <div className="flex flex-wrap gap-2">
            {coins.map(coin => (
              <Button
                key={coin}
                onClick={() => setSelectedCoin(coin)}
                variant={selectedCoin === coin ? 'default' : 'outline'}
                size="sm"
                className={selectedCoin === coin 
                  ? 'bg-cyan-500 hover:bg-cyan-600' 
                  : 'border-gray-700 text-gray-300 hover:border-cyan-500'
                }
              >
                {coin === 'all' ? t('archive.allTime') : coin}
              </Button>
            ))}
          </div>
        </div>

        {/* News grid */}
        {displayedNews.length === 0 ? (
          <div className="text-center py-12 text-gray-400">
            <p>{t('archive.noResults')}</p>
          </div>
        ) : (
          <div className="space-y-8">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {paginatedNews.map((news) => (
                <NewsCard key={news.id} news={news} analysis={analyses[news.id]} />
              ))}
            </div>
            
            {/* Load more button */}
            {hasMoreNews && (
              <div className="flex justify-center">
                <Button
                  onClick={() => setCurrentPage(prev => prev + 1)}
                  className="btn-neon px-8 py-6"
                >
                  {t('home.loadMore')}
                </Button>
              </div>
            )}
            
            {/* Stats */}
            <div className="text-center text-sm text-gray-500">
              {t('common.showing')} {paginatedNews.length} {t('common.of')} {displayedNews.length}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ArchivePage;
