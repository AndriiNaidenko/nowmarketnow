import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Newspaper, Sparkles, Mail, Calendar, TrendingUp } from 'lucide-react';
import { useLanguage } from '@/i18n/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';
import AuthMenu from '@/components/AuthMenu';

const Header = () => {
  const location = useLocation();
  const { language, setLanguage, t } = useLanguage();
  const { user } = useAuth();
  
  const isActive = (path) => location.pathname === path;
  
  return (
    <header className="header-gradient sticky top-0 z-50">
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-3 group">
            <div className="relative">
              <Newspaper className="w-10 h-10 text-cyan-400" />
              <div className="absolute inset-0 bg-cyan-400 opacity-20 blur-xl group-hover:opacity-40 transition-opacity" />
            </div>
            <div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text text-transparent">
                {t('header.title')}
              </h1>
              <p className="text-xs text-gray-400">{t('header.subtitle')}</p>
            </div>
          </Link>
          
          <nav className="hidden md:flex items-center gap-6">
            <Link 
              to="/" 
              className={`text-sm font-medium transition-colors ${
                isActive('/') ? 'text-cyan-400' : 'text-gray-400 hover:text-cyan-400'
              }`}
            >
              {t('header.news')}
            </Link>
            <Link 
              to="/premium" 
              className={`flex items-center gap-2 text-sm font-medium transition-colors ${
                isActive('/premium') ? 'text-purple-400' : 'text-gray-400 hover:text-purple-400'
              }`}
            >
              <Sparkles className="w-4 h-4" />
              {t('header.premium')}
            </Link>
            
            {/* Top of the Day link removed */}
            <a 
              href="https://t.me/marketnow_ai?direct" 
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm font-medium text-gray-400 hover:text-cyan-400 transition-colors flex items-center gap-2"
            >
              <Mail className="w-4 h-4" />
              {t('header.contacts')}
            </a>
            
            {/* Language Switcher */}
            <div className="flex items-center gap-1 border-l border-gray-700 pl-6">
              <button
                onClick={() => setLanguage('ru')}
                className={`px-3 py-1 rounded-lg text-sm font-medium transition-all ${
                  language === 'ru'
                    ? 'bg-gradient-to-r from-cyan-500 to-purple-500 text-white shadow-lg shadow-cyan-500/50'
                    : 'text-gray-400 hover:text-cyan-400'
                }`}
                data-testid="lang-ru"
              >
                RU
              </button>
              <span className="text-gray-600">|</span>
              <button
                onClick={() => setLanguage('en')}
                className={`px-3 py-1 rounded-lg text-sm font-medium transition-all ${
                  language === 'en'
                    ? 'bg-gradient-to-r from-cyan-500 to-purple-500 text-white shadow-lg shadow-cyan-500/50'
                    : 'text-gray-400 hover:text-cyan-400'
                }`}
                data-testid="lang-en"
              >
                EN
              </button>
            </div>
          </nav>
          
          {/* Auth Menu */}
          <div className="hidden md:block">
            <AuthMenu />
          </div>
          
          {/* Mobile: Language + Auth */}
          <div className="md:hidden flex items-center gap-2">
            <button
              onClick={() => setLanguage('ru')}
              className={`px-2 py-1 rounded text-xs font-medium ${
                language === 'ru' ? 'bg-cyan-500 text-white' : 'text-gray-400'
              }`}
            >
              RU
            </button>
            <button
              onClick={() => setLanguage('en')}
              className={`px-2 py-1 rounded text-xs font-medium ${
                language === 'en' ? 'bg-cyan-500 text-white' : 'text-gray-400'
              }`}
            >
              EN
            </button>
            <AuthMenu />
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;
