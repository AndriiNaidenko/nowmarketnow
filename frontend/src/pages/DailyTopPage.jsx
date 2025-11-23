import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { TrendingUp, Calendar } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import SEO from '../components/SEO';
import NewsCard from '../components/NewsCard';

const DailyTopPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [yesterdayTop, setYesterdayTop] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [yesterdayDate, setYesterdayDate] = useState('');
  
  const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';
  
  useEffect(() => {
    // Check if user is premium
    if (!user || !user.is_premium) {
      navigate('/');
      return;
    }
    
    loadYesterdayTop();
  }, [user, navigate]);
  
  const loadYesterdayTop = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('token');
      
      if (!token) {
        navigate('/login');
        return;
      }
      
      // Get yesterday's top-6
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
      
      // Get yesterday's data (first item in the array)
      if (data.days && data.days.length > 0) {
        const yesterday = data.days[0];
        setYesterdayTop(yesterday.news || []);
        setYesterdayDate(yesterday.date);
      }
      
      setLoading(false);
    } catch (err) {
      console.error('Error loading yesterday top:', err);
      setError('Ошибка загрузки данных');
      setLoading(false);
    }
  };
  
  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    const options = { day: 'numeric', month: 'long', weekday: 'long' };
    return date.toLocaleDateString('ru-RU', options);
  };
  
  if (loading) {
    return (
      <div className="min-h-screen bg-[#0a0a0f] flex items-center justify-center">
        <div className="text-cyan-400 text-lg">Загрузка...</div>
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
        title="Топ новости дня | Market Now"
        description="Топ-6 самых важных новостей вчерашнего дня"
      />
      
      <div className="min-h-screen bg-[#0a0a0f] pt-20 pb-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Header */}
          <div className="mb-8">
            <div className="flex items-center gap-3 mb-3">
              <TrendingUp className="w-10 h-10 text-yellow-400" />
              <h1 className="text-4xl font-bold text-white">
                Топ новости дня
              </h1>
            </div>
            
            {yesterdayDate && (
              <div className="flex items-center gap-2 mb-3">
                <Calendar className="w-5 h-5 text-gray-400" />
                <p className="text-gray-300 text-lg">
                  {formatDate(yesterdayDate)} (Вчера)
                </p>
              </div>
            )}
            
            <p className="text-gray-400">
              Топ-6 самых важных новостей за предыдущий день, отобранных алгоритмом AI Impact
            </p>
            
            <div className="mt-3 inline-flex items-center gap-2 px-3 py-1 bg-gradient-to-r from-yellow-500/20 to-orange-500/20 border border-yellow-500/30 rounded-full">
              <span className="text-yellow-400 text-sm">👑</span>
              <span className="text-yellow-400 text-sm font-medium">Premium</span>
            </div>
          </div>
          
          {/* News Grid */}
          {yesterdayTop.length === 0 ? (
            <div className="text-center py-12 text-gray-400">
              Нет данных за вчерашний день
            </div>
          ) : (
            <div className="space-y-6">
              {/* Top 3 - Large cards */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {yesterdayTop.slice(0, 3).map((news, index) => (
                  <div key={news.id} className="relative">
                    {/* Medal badge */}
                    <div className="absolute top-4 left-4 z-10">
                      <div className={`w-12 h-12 rounded-full flex items-center justify-center shadow-xl ${
                        index === 0 ? 'bg-gradient-to-br from-yellow-400 to-yellow-600' :
                        index === 1 ? 'bg-gradient-to-br from-gray-300 to-gray-400' :
                        'bg-gradient-to-br from-amber-600 to-amber-800'
                      }`}>
                        <span className="text-white font-bold text-xl">
                          {index === 0 ? '🥇' : index === 1 ? '🥈' : '🥉'}
                        </span>
                      </div>
                    </div>
                    <NewsCard news={news} />
                  </div>
                ))}
              </div>
              
              {/* Top 4-6 - Regular cards */}
              {yesterdayTop.length > 3 && (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {yesterdayTop.slice(3, 6).map((news, index) => (
                    <div key={news.id} className="relative">
                      {/* Number badge */}
                      <div className="absolute top-4 left-4 z-10 px-3 py-1 bg-gradient-to-r from-cyan-500 to-blue-500 rounded-full shadow-lg">
                        <span className="text-white font-bold text-sm">#{index + 4}</span>
                      </div>
                      <NewsCard news={news} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </>
  );
};

export default DailyTopPage;
