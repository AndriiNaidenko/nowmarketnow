import React, { createContext, useContext, useState, useEffect } from 'react';
import { en } from './locales/en';
import { ru } from './locales/ru';

const translations = { en, ru };

const LanguageContext = createContext();

export const useLanguage = () => {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used within LanguageProvider');
  }
  return context;
};

export const LanguageProvider = ({ children }) => {
  const [language, setLanguageState] = useState('en');

  useEffect(() => {
    // Check localStorage first
    const savedLang = localStorage.getItem('rs_lang');
    
    if (savedLang && (savedLang === 'en' || savedLang === 'ru')) {
      setLanguageState(savedLang);
    } else {
      // Detect browser language
      const browserLang = navigator.language || navigator.languages[0];
      const detectedLang = browserLang.toLowerCase().startsWith('ru') ? 'ru' : 'en';
      setLanguageState(detectedLang);
      localStorage.setItem('rs_lang', detectedLang);
    }
  }, []);

  const setLanguage = (lang) => {
    if (lang === 'en' || lang === 'ru') {
      setLanguageState(lang);
      localStorage.setItem('rs_lang', lang);
    }
  };

  const t = (key) => {
    const keys = key.split('.');
    let value = translations[language];
    
    for (const k of keys) {
      if (value && typeof value === 'object') {
        value = value[k];
      } else {
        return key; // Return key if translation not found
      }
    }
    
    return value || key;
  };

  // Helper to get content in current language
  const getLocalizedContent = (item, field) => {
    const langField = `${field}_${language}`;
    const fallbackField = `${field}_${language === 'en' ? 'ru' : 'en'}`;
    
    return item[langField] || item[fallbackField] || item[field] || '';
  };

  const value = {
    language,
    setLanguage,
    t,
    getLocalizedContent
  };

  return (
    <LanguageContext.Provider value={value}>
      {children}
    </LanguageContext.Provider>
  );
};