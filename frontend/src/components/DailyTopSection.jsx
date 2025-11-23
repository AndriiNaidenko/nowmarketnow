import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { TrendingUp, Calendar } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import NewsCard from './NewsCard';

const DailyTopSection = () => {
  const { user } = useAuth();
  const [dailyTop, setDailyTop] = useState([]);
  const [loading, setLoading] = useState(true);
  
  const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';
  
  useEffect(() => {
    loadDailyTop();
  }, []);
  
  const loadDailyTop = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/news/daily-top`);
      
      if (!response.ok) {
        throw new Error('Failed to load daily top');
      }
      
      const data = await response.json();
      setDailyTop(data.news || []);
      setLoading(false);
    } catch (error) {
      console.error('Error loading daily top:', error);
      setLoading(false);
    }
  };
  
  if (loading || dailyTop.length === 0) {
    return null;
  }
  
  return (
    <div className="container mx-auto px-4 mb-16">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <TrendingUp className="w-7 h-7 text-yellow-400" />
          <h2 className="text-2xl font-bold text-gray-100">
            Топ-6 новостей дня
          </h2>
          <div className="h-px flex-1 bg-gradient-to-r from-yellow-500 to-transparent" />
        </div>
        
        {/* Link to archive for premium users */}
        {user && user.is_premium && (
          <Link 
            to="/previous-days-top"
            className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-yellow-500/20 to-orange-500/20 border border-yellow-500/30 rounded-lg hover:border-yellow-500/50 transition-all"
          >
            <Calendar className="w-4 h-4 text-yellow-400" />
            <span className="text-yellow-400 text-sm font-medium">Архив топов</span>
            <span className="text-yellow-400 text-xs">👑</span>
          </Link>
        )}
      </div>
      
      {/* Description */}
      <p className="text-gray-400 mb-6">
        Самые важные новости за сегодня, отобранные по алгоритму AI Impact
        <span className="ml-2 text-xs text-gray-500">• Обновляется каждые 6 часов</span>
      </p>
      
      {/* News Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {dailyTop.map((news, index) => (
          <div key={news.id} className="relative">
            {/* Top badge */}
            <div className="absolute top-4 left-4 z-10 px-3 py-1 bg-gradient-to-r from-yellow-500 to-orange-500 rounded-full shadow-lg">
              <span className="text-white font-bold text-sm">#{index + 1}</span>
            </div>
            <NewsCard news={news} />
          </div>
        ))}
      </div>
    </div>
  );
};

export default DailyTopSection;
