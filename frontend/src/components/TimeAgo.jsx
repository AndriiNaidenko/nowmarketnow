import React, { useState, useEffect } from 'react';
import { useLanguage } from '@/i18n/LanguageContext';

const TimeAgo = ({ date, className = '' }) => {
  const { language } = useLanguage();
  const [timeAgo, setTimeAgo] = useState('');

  const getTimeAgo = (date) => {
    const now = new Date();
    const past = new Date(date);
    const diffInSeconds = Math.floor((now - past) / 1000);

    if (diffInSeconds < 60) {
      return language === 'ru' 
        ? `${diffInSeconds} сек. назад`
        : `${diffInSeconds}s ago`;
    }

    const diffInMinutes = Math.floor(diffInSeconds / 60);
    if (diffInMinutes < 60) {
      return language === 'ru' 
        ? `${diffInMinutes} мин. назад`
        : `${diffInMinutes}m ago`;
    }

    const diffInHours = Math.floor(diffInMinutes / 60);
    if (diffInHours < 24) {
      return language === 'ru' 
        ? `${diffInHours} ч. назад`
        : `${diffInHours}h ago`;
    }

    const diffInDays = Math.floor(diffInHours / 24);
    if (diffInDays < 7) {
      return language === 'ru' 
        ? `${diffInDays} ${diffInDays === 1 ? 'день' : diffInDays < 5 ? 'дня' : 'дней'} назад`
        : `${diffInDays}d ago`;
    }

    const diffInWeeks = Math.floor(diffInDays / 7);
    if (diffInWeeks < 4) {
      return language === 'ru' 
        ? `${diffInWeeks} ${diffInWeeks === 1 ? 'неделю' : diffInWeeks < 5 ? 'недели' : 'недель'} назад`
        : `${diffInWeeks}w ago`;
    }

    const diffInMonths = Math.floor(diffInDays / 30);
    if (diffInMonths < 12) {
      return language === 'ru' 
        ? `${diffInMonths} ${diffInMonths === 1 ? 'месяц' : diffInMonths < 5 ? 'месяца' : 'месяцев'} назад`
        : `${diffInMonths}mo ago`;
    }

    const diffInYears = Math.floor(diffInDays / 365);
    return language === 'ru' 
      ? `${diffInYears} ${diffInYears === 1 ? 'год' : diffInYears < 5 ? 'года' : 'лет'} назад`
      : `${diffInYears}y ago`;
  };

  useEffect(() => {
    const updateTime = () => {
      setTimeAgo(getTimeAgo(date));
    };

    updateTime();
    // Update every minute
    const interval = setInterval(updateTime, 60000);

    return () => clearInterval(interval);
  }, [date, language]);

  return (
    <span className={className} title={new Date(date).toLocaleString()}>
      {timeAgo}
    </span>
  );
};

export default TimeAgo;
