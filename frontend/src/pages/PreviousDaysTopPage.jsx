import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../i18n/LanguageContext';
import SEO from '../components/SEO';
import NewsCard from '../components/NewsCard';

const PreviousDaysTopPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { t } = useLanguage();
  
  const [daysData, setDaysData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';
  
  useEffect(() => {
    // Check if user is premium
    if (!user || !user.is_premium) {
      navigate('/');
      return;
    }
    
    loadPreviousDaysTop();
  }, [user, navigate]);
  
  const loadPreviousDaysTop = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      
      if (!token) {
        navigate('/login');
        return;
      }
      
      const response = await fetch(`${BACKEND_URL}/api/news/previous-days-top`, {
        headers: {
          'Authorization': `Bearer ${token}`
        },
        credentials: 'include'
      });
      
      if (response.status === 403) {
        setError('Эта функция доступна только для Premium подписчиков');
        setTimeout(() => navigate('/'), 2000);
        return;
      }
      
      if (!response.ok) {
        throw new Error('Failed to load data');
      }
      
      const data = await response.json();
      setDaysData(data.days || []);
      setLoading(false);
    } catch (err) {
      console.error('Error loading previous days top:', err);
      setError('Ошибка загрузки данных');
      setLoading(false);
    }
  };
  
  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    
    if (date.toDateString() === yesterday.toDateString()) {
      return 'Вчера';
    }
    
    const options = { day: 'numeric', month: 'long', weekday: 'long' };
    return date.toLocaleDateString('ru-RU', options);
  };
  
  if (loading) {
    return (
      <div className="min-h-screen bg-[#0a0a0f] pt-20 pb-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Header skeleton */}
          <div className="mb-8">
            <div className="h-10 bg-gray-800 rounded w-96 mb-3 animate-pulse"></div>
            <div className="h-6 bg-gray-800 rounded w-64 animate-pulse"></div>
          </div>
          
          {/* Days skeleton */}
          <div className="space-y-12">
            {[1, 2, 3].map((i) => (
              <div key={i} className="space-y-4">
                <div className="h-8 bg-gray-800 rounded w-48 animate-pulse"></div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {[1, 2, 3, 4, 5, 6].map((j) => (
                    <div key={j} className="h-64 bg-gray-800 rounded animate-pulse"></div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }
  
  if (error) {
    return (
      <div className="min-h-screen bg-[#0a0a0f] flex items-center justify-center">
        <div className="text-red-400 text-lg">{error}</div>
      </div>
    );
  }
  
  return (
    <>
      <SEO 
        title="Топ новости предыдущих дней | Market Now"
        description="Архив топ-6 новостей за последние 7 дней"
      />
      
      <div className="min-h-screen bg-[#0a0a0f] pt-20 pb-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Header */}
          <div className="mb-8">
            <div className="flex items-center gap-3 mb-2">
              <span className="text-4xl">📊</span>
              <h1 className="text-4xl font-bold text-white">
                Топ новости предыдущих дней
              </h1>
            </div>
            <p className="text-gray-400 text-lg">
              Архив самых важных новостей за последние 7 дней
            </p>
            <div className="mt-2 inline-flex items-center gap-2 px-3 py-1 bg-gradient-to-r from-yellow-500/20 to-orange-500/20 border border-yellow-500/30 rounded-full">
              <span className="text-yellow-400 text-sm">👑</span>
              <span className="text-yellow-400 text-sm font-medium">Premium</span>
            </div>
          </div>
          
          {/* Days List */}
          {daysData.length === 0 ? (
            <div className="text-center py-12 text-gray-400">
              Нет данных за предыдущие дни
            </div>
          ) : (
            <div className="space-y-12">
              {daysData.map((day) => (
                <div key={day.date} className="space-y-4">
                  {/* Day Header */}
                  <div className="border-l-4 border-cyan-500 pl-4">
                    <h2 className="text-2xl font-bold text-white">
                      {formatDate(day.date)}
                    </h2>
                    <p className="text-gray-400 text-sm mt-1">
                      Топ-{day.count} новостей дня
                    </p>
                  </div>
                  
                  {/* News Grid */}
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {day.news.map((news) => (
                      <NewsCard 
                        key={news.id} 
                        news={news}
                        showBadge={true}
                        badgeText={`#${day.news.indexOf(news) + 1} дня`}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </>
  );
};

export default PreviousDaysTopPage;
