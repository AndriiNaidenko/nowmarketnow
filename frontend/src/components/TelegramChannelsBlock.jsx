import React from 'react';
import { useLanguage } from '../i18n/LanguageContext';

const TelegramChannelsBlock = () => {
  const { language } = useLanguage();
  
  const channels = language === 'ru' 
    ? {
        title: "Подпишитесь на наш Telegram канал",
        subtitle: "Получайте горячие новости и ежедневные дайджесты",
        channelName: "@ai_marketnow",
        channelUrl: "https://t.me/ai_marketnow",
        buttonText: "Подписаться",
        features: [
          "⚡️ Срочные новости при top_score 75-89",
          "📊 Топ-3 дайджест каждые 3 часа",
          "🤖 AI-анализ и прогнозы"
        ]
      }
    : {
        title: "Subscribe to our Telegram channel",
        subtitle: "Get hot news and daily digests",
        channelName: "@marketnow_ai",
        channelUrl: "https://t.me/marketnow_ai",
        buttonText: "Subscribe",
        features: [
          "⚡️ Breaking news at top_score 75-89",
          "📊 Top-3 digest every 3 hours",
          "🤖 AI analysis and forecasts"
        ]
      };
  
  return (
    <div className="container mx-auto px-4 mb-12">
      <div className="relative overflow-hidden rounded-2xl border border-cyan-500/30 bg-gradient-to-br from-cyan-500/10 via-blue-500/5 to-purple-500/10 backdrop-blur-sm">
        {/* Background pattern */}
        <div className="absolute inset-0 opacity-5">
          <div className="absolute inset-0" style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.4'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")`
          }} />
        </div>
        
        <div className="relative p-6 md:p-8 flex flex-col md:flex-row items-center gap-6">
          {/* Left side - Icon */}
          <div className="flex-shrink-0">
            <div className="w-20 h-20 md:w-24 md:h-24 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center shadow-xl shadow-cyan-500/50">
              <svg className="w-12 h-12 md:w-14 md:h-14 text-white" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.74-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/>
              </svg>
            </div>
          </div>
          
          {/* Middle - Content */}
          <div className="flex-1 text-center md:text-left">
            <h3 className="text-2xl md:text-3xl font-bold text-white mb-2">
              {channels.title}
            </h3>
            <p className="text-gray-300 mb-4">
              {channels.subtitle}
            </p>
            
            {/* Features */}
            <div className="flex flex-wrap gap-3 justify-center md:justify-start">
              {channels.features.map((feature, idx) => (
                <div key={idx} className="flex items-center gap-2 text-sm text-gray-300 bg-white/5 px-3 py-1 rounded-full border border-white/10">
                  <span>{feature}</span>
                </div>
              ))}
            </div>
          </div>
          
          {/* Right side - CTA */}
          <div className="flex-shrink-0 flex flex-col items-center gap-3">
            <a
              href={channels.channelUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-8 py-4 bg-gradient-to-r from-cyan-500 to-blue-500 text-white font-bold text-lg rounded-xl hover:shadow-2xl hover:shadow-cyan-500/50 transition-all transform hover:scale-105 flex items-center gap-2"
            >
              <svg className="w-6 h-6" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 00-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.74-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/>
              </svg>
              {channels.buttonText}
            </a>
            
            <span className="text-cyan-400 font-mono text-sm">
              {channels.channelName}
            </span>
          </div>
        </div>
        
        {/* Glow effect */}
        <div className="absolute -bottom-1 left-0 right-0 h-1 bg-gradient-to-r from-transparent via-cyan-500 to-transparent opacity-50" />
      </div>
    </div>
  );
};

export default TelegramChannelsBlock;
