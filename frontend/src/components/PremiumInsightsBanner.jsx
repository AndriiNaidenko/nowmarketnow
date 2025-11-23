import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, ArrowRight, TrendingUp } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';

const PremiumInsightsBanner = () => {
  const navigate = useNavigate();
  const { language } = useLanguage();
  
  return (
    <div className="container mx-auto px-4 mb-16">
      <div 
        onClick={() => navigate('/premium-insights')}
        className="relative overflow-hidden rounded-2xl border border-cyan-500/30 bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 hover:border-cyan-500/60 transition-all duration-300 cursor-pointer group"
      >
        {/* Background pattern */}
        <div className="absolute inset-0 opacity-10">
          <div className="absolute inset-0" style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%2300d4ff' fill-opacity='0.4'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")`
          }} />
        </div>
        
        {/* Glow effect */}
        <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/0 via-cyan-500/10 to-purple-500/0 opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
        
        <div className="relative p-8 md:p-10">
          <div className="flex flex-col md:flex-row items-center gap-6">
            {/* Left side - Icon */}
            <div className="flex-shrink-0">
              <div className="w-24 h-24 rounded-2xl bg-gradient-to-br from-cyan-400 via-purple-400 to-pink-400 flex items-center justify-center shadow-2xl shadow-cyan-500/50 group-hover:scale-110 transition-transform duration-300">
                <span className="text-5xl">💎</span>
              </div>
            </div>
            
            {/* Middle - Content */}
            <div className="flex-1 text-center md:text-left">
              <div className="flex items-center gap-3 mb-2 justify-center md:justify-start">
                <h2 className="text-3xl md:text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-400">
                  Premium Insights
                </h2>
                <span className="px-3 py-1 bg-yellow-500/20 text-yellow-400 text-xs font-medium rounded-full border border-yellow-500/30">
                  👑 Premium
                </span>
              </div>
              
              <p className="text-gray-300 text-lg mb-4">
                {language === 'ru' 
                  ? 'Топ-6 самых важных новостей за сегодня с глубокой AI-аналитикой'
                  : 'Top-6 most important news for today with deep AI analytics'}
              </p>
              
              {/* Features */}
              <div className="flex flex-wrap gap-3 justify-center md:justify-start">
                <div className="flex items-center gap-2 text-sm text-cyan-400 bg-cyan-500/10 px-3 py-1.5 rounded-full border border-cyan-500/30">
                  <TrendingUp className="w-4 h-4" />
                  <span>{language === 'ru' ? 'AI Impact Score' : 'AI Impact Score'}</span>
                </div>
                <div className="flex items-center gap-2 text-sm text-purple-400 bg-purple-500/10 px-3 py-1.5 rounded-full border border-purple-500/30">
                  <Sparkles className="w-4 h-4" />
                  <span>{language === 'ru' ? 'Обновляется каждые 6 часов' : 'Updated every 6 hours'}</span>
                </div>
              </div>
            </div>
            
            {/* Right side - CTA */}
            <div className="flex-shrink-0">
              <button className="px-8 py-4 bg-gradient-to-r from-cyan-500 to-purple-500 text-white font-bold text-lg rounded-xl hover:shadow-2xl hover:shadow-cyan-500/50 transition-all transform group-hover:scale-105 flex items-center gap-3">
                <span>{language === 'ru' ? 'Смотреть' : 'View'}</span>
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </button>
            </div>
          </div>
        </div>
        
        {/* Bottom glow */}
        <div className="absolute -bottom-1 left-0 right-0 h-1 bg-gradient-to-r from-transparent via-cyan-500 to-transparent opacity-50 group-hover:opacity-100 transition-opacity" />
      </div>
    </div>
  );
};

export default PremiumInsightsBanner;
