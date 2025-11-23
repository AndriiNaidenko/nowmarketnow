import React, { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Loader2, Sparkles, ArrowLeft, TrendingUp, TrendingDown, Clock, Shield } from 'lucide-react';
import { Separator } from '@/components/ui/separator';
import PremiumLock from '@/components/PremiumLock';
import AffiliateBlock from '@/components/AffiliateBlock';
import SEO from '@/components/SEO';
import FormattedNewsContent from '@/components/FormattedNewsContent';
import { useLanguage } from '@/i18n/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const NewsDetailPage = () => {
  const { id } = useParams();
  const { language, t, getLocalizedContent } = useLanguage();
  const { isPremium: userIsPremium } = useAuth();
  const [news, setNews] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [analysisStatus, setAnalysisStatus] = useState('none'); // 'none' | 'generating' | 'ready' | 'error'
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState('');
  const [showFloatingButton, setShowFloatingButton] = useState(false);
  const pollingIntervalRef = useRef(null);
  const pollingStartTimeRef = useRef(null);
  const pollingAttemptsRef = useRef(0);
  const analysisRef = useRef(null);

  const loadNews = async () => {
    setLoading(true);
    try {
      const newsResponse = await axios.get(`${API}/news/${id}?lang=${language}`);
      setNews(newsResponse.data);
      
      // IMPORTANT: Always show button, never auto-load analysis
      // This creates the illusion that AI generates for each user individually
      setAnalysisStatus('none');
    } catch (error) {
      console.error('Error loading news:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNews();
    
    return () => {
      stopPolling();
    };
  }, [id, language]);

  // Handle scroll to show/hide floating button
  useEffect(() => {
    const handleScroll = () => {
      // Show button after scrolling 400px
      setShowFloatingButton(window.scrollY > 400);
    };

    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const stopPolling = () => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }
    pollingStartTimeRef.current = null;
    pollingAttemptsRef.current = 0;
  };

  const startPolling = () => {
    if (pollingIntervalRef.current) return;
    
    pollingStartTimeRef.current = Date.now();
    pollingAttemptsRef.current = 0;
    
    pollingIntervalRef.current = setInterval(async () => {
      try {
        pollingAttemptsRef.current += 1;
        const elapsedTime = Date.now() - pollingStartTimeRef.current;
        
        // Timeout after 120 seconds (2 minutes) or 40 attempts - longer for AI generation
        if (elapsedTime > 120000 || pollingAttemptsRef.current > 40) {
          stopPolling();
          setAnalysisStatus('error');
          setErrorMessage(language === 'ru' 
            ? 'AI-анализ занимает больше времени, чем обычно. Попробуйте обновить страницу через минуту или попробуйте позже.' 
            : 'AI analysis is taking longer than usual. Try refreshing the page in a minute or try again later.');
          return;
        }
        
        const response = await axios.post(`${API}/news/${id}/analyze`);
        
        if (response.data.status === 'ready') {
          setAnalysis(response.data.analysis);
          setAnalysisStatus('ready');
          stopPolling();
        } else if (response.data.status === 'error') {
          stopPolling();
          setAnalysisStatus('error');
          setErrorMessage(language === 'ru' 
            ? 'Ошибка генерации анализа. Попробуйте ещё раз.' 
            : 'Error generating analysis. Please try again.');
        }
      } catch (error) {
        console.error('Error polling analysis:', error);
        pollingAttemptsRef.current += 1;
        
        // If too many errors, stop polling
        if (pollingAttemptsRef.current > 5) {
          stopPolling();
          setAnalysisStatus('error');
          setErrorMessage(language === 'ru' 
            ? 'Ошибка соединения. Проверьте интернет и попробуйте снова.' 
            : 'Connection error. Check your internet and try again.');
        }
      }
    }, 3000); // Poll every 3 seconds
  };

  const scrollToAnalysis = () => {
    analysisRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const generateAnalysis = async () => {
    setAnalysisStatus('generating');
    setErrorMessage('');
    
    // Scroll to analysis section
    setTimeout(scrollToAnalysis, 100);
    
    try {
      // Show "generating" state for at least 3-5 seconds to create illusion
      const minDelay = 3000 + Math.random() * 2000; // 3-5 seconds
      const startTime = Date.now();
      
      const response = await axios.post(`${API}/news/${id}/analyze`, null, {
        timeout: 10000 // 10 second timeout for initial request
      });
      
      if (response.data.status === 'ready') {
        // Analysis was cached - but show generating animation
        const elapsed = Date.now() - startTime;
        const remainingDelay = Math.max(0, minDelay - elapsed);
        
        // Wait remaining time to complete the illusion
        await new Promise(resolve => setTimeout(resolve, remainingDelay));
        
        setAnalysis(response.data.analysis);
        setAnalysisStatus('ready');
        
        // Scroll to analysis after generation
        setTimeout(scrollToAnalysis, 500);
      } else if (response.data.status === 'in_progress') {
        // Real generation in progress - start polling
        startPolling();
      }
    } catch (error) {
      console.error('Error generating analysis:', error);
      setAnalysisStatus('error');
      setErrorMessage(language === 'ru' 
        ? 'Не удалось создать анализ. Попробуйте ещё раз.' 
        : 'Failed to generate analysis. Please try again.');
    }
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

  if (!news) {
    return (
      <>
        <SEO 
          title={t('seo.homeTitle')}
          description={t('seo.homeDescription')}
          url="/"
        />
        <div className="text-center py-12 text-gray-400">{t('newsDetail.notCreated')}</div>
      </>
    );
  }

  const getSentimentIcon = (sentiment) => {
    if (!sentiment) return null;
    const sentimentLower = sentiment.toLowerCase();
    if (sentimentLower.includes('bull') || sentimentLower.includes('бычь')) return <TrendingUp className="w-5 h-5 text-green-500" />;
    if (sentimentLower.includes('bear') || sentimentLower.includes('медвеж')) return <TrendingDown className="w-5 h-5 text-red-500" />;
    return null;
  };

  const getImpactFires = (score) => {
    if (!score) return '';
    return '🔥'.repeat(score);
  };

  const formatUpdateTime = (isoString) => {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleTimeString(language === 'ru' ? 'ru-RU' : 'en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  // Get localized news content
  const newsTitle = getLocalizedContent(news, 'title');
  const newsContent = getLocalizedContent(news, 'content');
  const newsDescription = analysis?.free_content?.brief_description || (newsContent ? newsContent.substring(0, 150) : '');

  return (
    <div className="container mx-auto px-4 py-8 max-w-5xl">
      {/* SEO Meta Tags */}
      <SEO 
        title={`${newsTitle} ${t('seo.newsTitle')}`}
        description={newsDescription}
        image={news.image_url}
        url={`/news/${id}`}
        type="article"
        article={true}
      />
      
      <Link to="/" className="inline-flex items-center gap-2 text-cyan-400 hover:text-cyan-300 mb-6 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        {t('newsDetail.backToNews')}
      </Link>

      {/* AI Preview Card - Prominent placement BEFORE news content */}
      {analysisStatus === 'none' && (
        <Card className="bg-gradient-to-br from-cyan-500/10 via-[#1a1a1f] to-purple-500/10 border-2 border-cyan-500/50 mb-6 hover:border-cyan-400/70 transition-all duration-300 shadow-lg shadow-cyan-500/20">
          <CardContent className="py-8">
            <div className="flex flex-col md:flex-row items-center gap-6">
              <div className="flex-shrink-0">
                <div className="relative">
                  <div className="w-20 h-20 rounded-full bg-gradient-to-br from-cyan-400 to-purple-500 flex items-center justify-center">
                    <Sparkles className="w-10 h-10 text-white" />
                  </div>
                  <div className="absolute inset-0 bg-cyan-400 opacity-30 blur-2xl animate-pulse rounded-full" />
                </div>
              </div>
              <div className="flex-1 text-center md:text-left">
                <h3 className="text-2xl font-bold text-gray-100 mb-2 flex items-center justify-center md:justify-start gap-2">
                  <span className="bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">
                    {language === 'ru' ? '🤖 AI-Анализ доступен!' : '🤖 AI Analysis Available!'}
                  </span>
                </h3>
                <p className="text-gray-300 mb-4 max-w-2xl">
                  {language === 'ru' 
                    ? 'Получите детальный AI-анализ рынка, рисков, сценариев и прогнозов для этой новости. Создание занимает всего 5 секунд!' 
                    : 'Get detailed AI analysis of market impact, risks, scenarios, and forecasts for this news. Generation takes only 5 seconds!'
                  }
                </p>
                <Button
                  onClick={generateAnalysis}
                  className="btn-neon px-6 py-3 text-base"
                  data-testid="generate-analysis-btn-top"
                >
                  <Sparkles className="w-5 h-5 mr-2" />
                  {language === 'ru' ? 'Сгенерировать сейчас' : 'Generate Now'}
                </Button>
              </div>
              <div className="flex-shrink-0 text-center">
                <div className="text-4xl font-bold text-cyan-400 mb-1">FREE</div>
                <div className="text-xs text-gray-400 uppercase tracking-wide">
                  {language === 'ru' ? 'Базовый анализ' : 'Basic Analysis'}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* News content */}
      <Card className="bg-[#1a1a1f] border-gray-800 mb-6">
        <CardHeader>
          <div className="flex flex-wrap gap-2 mb-4">
            {news.coins?.map((coin, idx) => (
              <Badge key={idx} className="bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
                {coin}
              </Badge>
            ))}
          </div>
          <CardTitle className="text-3xl text-gray-100 leading-tight">{newsTitle}</CardTitle>
          <div className="flex items-center gap-2 text-sm text-gray-400 mt-4">
            <span>{t('newsDetail.source')}: {news.source_name}</span>
            <span>•</span>
            <a href={news.source_url} target="_blank" rel="noopener noreferrer" className="text-cyan-400 hover:underline">
              {t('newsDetail.original')}
            </a>
          </div>
        </CardHeader>
        {news.image_url && (
          <div className="px-6">
            <img src={news.image_url} alt={newsTitle} className="w-full h-80 object-cover rounded-lg" />
          </div>
        )}
        <CardContent className="pt-6">
          <FormattedNewsContent content={newsContent} />
        </CardContent>
      </Card>

      {/* Analysis section - Generate button for UX effect */}
      <div ref={analysisRef}>
      {analysisStatus === 'none' && (
        <Card className="bg-gradient-to-br from-[#1a1a1f] to-[#252530] border-cyan-500/30">
          <CardContent className="py-12 text-center space-y-6">
            <div className="flex justify-center">
              <div className="relative">
                <Sparkles className="w-16 h-16 text-cyan-400" />
                <div className="absolute inset-0 bg-cyan-400 opacity-20 blur-xl animate-pulse" />
              </div>
            </div>
            <div>
              <h3 className="text-2xl font-bold text-gray-100 mb-2">
                {language === 'ru' ? 'Получите AI-анализ' : 'Get AI Analysis'}
              </h3>
              <p className="text-gray-400 max-w-md mx-auto">
                {language === 'ru' 
                  ? 'Создайте профессиональный AI-анализ для этой новости одним кликом' 
                  : 'Generate professional AI analysis for this news with one click'
                }
              </p>
            </div>
            <Button
              onClick={generateAnalysis}
              className="btn-neon px-8 py-6 text-lg"
              data-testid="generate-analysis-btn"
            >
              <Sparkles className="w-5 h-5 mr-2" />
              {language === 'ru' ? 'Сгенерировать AI-анализ' : 'Generate AI analysis'}
            </Button>
          </CardContent>
        </Card>
      )}

      {analysisStatus === 'generating' && (
        <Card className="bg-gradient-to-br from-[#1a1a1f] to-[#252530] border-cyan-500/30">
          <CardContent className="py-16 text-center space-y-6">
            <div className="flex justify-center">
              <div className="relative">
                <Loader2 className="w-16 h-16 text-cyan-400 animate-spin" />
                <div className="absolute inset-0 bg-cyan-400 opacity-20 blur-xl animate-pulse" />
              </div>
            </div>
            <div>
              <h3 className="text-2xl font-bold text-gray-100 mb-2">
                {language === 'ru' ? 'AI создаёт персональный анализ...' : 'AI is creating your personal analysis...'}
              </h3>
              <p className="text-gray-400 mb-2">
                {language === 'ru' 
                  ? 'Анализируем рыночное влияние, сентимент и риски...' 
                  : 'Analyzing market impact, sentiment, and risks...'
                }
              </p>
              <p className="text-gray-500 text-sm">
                {language === 'ru' 
                  ? 'Это займёт всего несколько секунд' 
                  : 'This will only take a few seconds'
                }
              </p>
            </div>
            
            {/* Skeleton loaders */}
            <div className="max-w-2xl mx-auto space-y-3 mt-8">
              {[1, 2, 3].map(i => (
                <div key={i} className="h-4 bg-gray-800 rounded animate-pulse" style={{width: `${100 - i * 10}%`}} />
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {analysisStatus === 'error' && (
        <Card className="bg-gradient-to-br from-red-900/20 to-[#252530] border-red-500/30">
          <CardContent className="py-12 text-center space-y-6">
            <div className="flex justify-center">
              <div className="relative">
                <div className="w-16 h-16 rounded-full bg-red-500/20 flex items-center justify-center">
                  <span className="text-4xl">⚠️</span>
                </div>
              </div>
            </div>
            <div>
              <h3 className="text-2xl font-bold text-red-400 mb-2">
                {language === 'ru' ? 'Ошибка генерации' : 'Generation Error'}
              </h3>
              <p className="text-gray-400 max-w-md mx-auto">
                {errorMessage || (language === 'ru' 
                  ? 'Произошла ошибка при создании анализа' 
                  : 'An error occurred while generating analysis'
                )}
              </p>
            </div>
            <Button
              onClick={generateAnalysis}
              className="btn-neon px-8 py-6 text-lg"
            >
              <Sparkles className="w-5 h-5 mr-2" />
              {language === 'ru' ? 'Попробовать снова' : 'Try again'}
            </Button>
          </CardContent>
        </Card>
      )}

      {analysisStatus === 'ready' && analysis && (
        <>
          <Tabs defaultValue="free" className="w-full">
            <TabsList className="grid w-full grid-cols-2 bg-[#1a1a1f] border border-gray-800">
              <TabsTrigger
                value="free"
                className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white"
              >
                🆓 {t('newsDetail.freeContent')}
              </TabsTrigger>
              <TabsTrigger
                value="premium"
                className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-purple-500 data-[state=active]:to-pink-600 data-[state=active]:text-white"
              >
                💎 {t('newsDetail.premiumAnalysis')}
              </TabsTrigger>
            </TabsList>

            <TabsContent value="free" className="mt-6">
              <Card className="bg-[#1a1a1f] border-gray-800">
                <CardHeader>
                  <CardTitle className="text-2xl text-gray-100">
                    {getLocalizedContent(analysis?.free_content, 'headline') || t('newsDetail.freeContent')}
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-6">
                  {getLocalizedContent(analysis?.free_content, 'brief_description') && (
                    <>
                      <div>
                        <h4 className="font-semibold text-gray-100 mb-2">📋 {t('newsDetail.briefDescription')}:</h4>
                        <p className="text-gray-300 leading-relaxed">
                          {getLocalizedContent(analysis.free_content, 'brief_description')}
                        </p>
                      </div>
                      <Separator className="bg-gray-800" />
                    </>
                  )}

                  {getLocalizedContent(analysis?.free_content, 'for_beginners') && (
                    <>
                      <div className="bg-blue-500/5 border border-blue-500/20 p-4 rounded-lg">
                        <h4 className="font-semibold text-gray-100 mb-2 flex items-center gap-2">
                          💡 {t('newsDetail.forBeginners')}:
                        </h4>
                        <p className="text-gray-300">
                          {getLocalizedContent(analysis.free_content, 'for_beginners')}
                        </p>
                      </div>
                      <Separator className="bg-gray-800" />
                    </>
                  )}

                  {analysis?.free_content && getLocalizedContent(analysis.free_content, 'tags') && getLocalizedContent(analysis.free_content, 'tags').length > 0 && (
                    <>
                      <div>
                        <h4 className="font-semibold text-gray-100 mb-3">🏷️ {t('newsDetail.tags')}:</h4>
                        <div className="flex flex-wrap gap-2">
                          {getLocalizedContent(analysis.free_content, 'tags').map((tag, idx) => (
                            <Badge key={idx} variant="outline" className="border-cyan-500/30 text-cyan-400">
                              {tag}
                            </Badge>
                          ))}
                        </div>
                      </div>
                      <Separator className="bg-gray-800" />
                    </>
                  )}

                  {/* AI Impact Score */}
                  {news.top_score !== undefined && news.top_score > 0 && (
                    <div className="mb-6">
                      <div className={`relative overflow-hidden rounded-2xl p-6 ${
                        news.top_score >= 90 ? 'bg-gradient-to-br from-purple-600 via-pink-600 to-purple-700' :
                        news.top_score >= 75 ? 'bg-gradient-to-br from-yellow-500 via-orange-500 to-red-500' :
                        news.top_score >= 50 ? 'bg-gradient-to-br from-blue-500 via-cyan-500 to-blue-600' :
                        'bg-gradient-to-br from-gray-600 via-gray-500 to-gray-600'
                      }`}>
                        <div className="relative z-10 flex items-center justify-between">
                          <div>
                            <p className="text-white/80 text-sm font-medium mb-1">
                              {language === 'ru' ? 'AI Impact Score' : 'AI Impact Score'}
                            </p>
                            <div className="flex items-center gap-3">
                              <span className="text-5xl">⚡</span>
                              <span className="text-6xl font-bold text-white">
                                {Math.round(news.top_score)}
                              </span>
                              <span className="text-3xl text-white/60">/100</span>
                            </div>
                          </div>
                          <div className="text-right">
                            <p className="text-white/80 text-sm mb-2">
                              {language === 'ru' ? 'Рейтинг' : 'Rating'}
                            </p>
                            <p className="text-2xl font-bold text-white">
                              {news.top_score >= 90 ? (language === 'ru' ? '🌟 Премиум' : '🌟 Premium') :
                               news.top_score >= 75 ? (language === 'ru' ? '🔥 Важно' : '🔥 Important') :
                               news.top_score >= 50 ? (language === 'ru' ? '💡 Интересно' : '💡 Interesting') :
                               (language === 'ru' ? '📰 Стандарт' : '📰 Standard')}
                            </p>
                          </div>
                        </div>
                        {/* Decorative elements */}
                        <div className="absolute top-0 right-0 w-64 h-64 bg-white/5 rounded-full -mr-32 -mt-32"></div>
                        <div className="absolute bottom-0 left-0 w-48 h-48 bg-white/5 rounded-full -ml-24 -mb-24"></div>
                      </div>
                    </div>
                  )}

                  {analysis?.free_content?.market_impact && (
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      {getLocalizedContent(analysis.free_content.market_impact, 'level') && (
                        <div className="bg-gray-800/50 p-4 rounded-lg">
                          <h4 className="font-semibold text-gray-400 mb-1 text-sm">{t('newsDetail.marketImpact')}:</h4>
                          <p className="text-xl font-bold text-cyan-400">
                            {getLocalizedContent(analysis.free_content.market_impact, 'level')}
                          </p>
                        </div>
                      )}
                      {getLocalizedContent(analysis.free_content.market_impact, 'sentiment') && (
                        <div className="bg-gray-800/50 p-4 rounded-lg">
                          <h4 className="font-semibold text-gray-400 mb-1 text-sm">{t('newsDetail.sentiment')}:</h4>
                          <div className="flex items-center gap-2">
                            {getSentimentIcon(getLocalizedContent(analysis.free_content.market_impact, 'sentiment'))}
                            <p className="text-xl font-bold text-gray-100">
                              {getLocalizedContent(analysis.free_content.market_impact, 'sentiment')}
                            </p>
                          </div>
                        </div>
                      )}
                      {analysis.free_content.market_impact.score && (
                        <div className="bg-gray-800/50 p-4 rounded-lg">
                          <h4 className="font-semibold text-gray-400 mb-1 text-sm">{t('newsDetail.importance')}:</h4>
                          <p className="text-2xl">{getImpactFires(analysis.free_content.market_impact.score)}</p>
                        </div>
                      )}
                    </div>
                  )}
                  
                  {/* AI timestamp */}
                  {analysis.analysis_updated_at && (
                    <div className="text-xs text-gray-500 text-center pt-4 border-t border-gray-800">
                      {language === 'ru' ? 'Ответ сгенерирован AI, обновлено: ' : 'Answer generated by AI, updated at: '}
                      {formatUpdateTime(analysis.analysis_updated_at)}
                    </div>
                  )}
                </CardContent>
              </Card>
              
              {/* Affiliate Block after free content */}
              <AffiliateBlock variant="inline" />
            </TabsContent>

            <TabsContent value="premium" className="mt-6">
              {!userIsPremium ? (
                <PremiumLock />
              ) : (
                <Card className="bg-[#1a1a1f] border-purple-500/30">
                  <CardHeader>
                    <CardTitle className="text-2xl flex items-center gap-2 text-gray-100">
                      <Sparkles className="w-6 h-6 text-purple-400" />
                      {t('newsDetail.premiumAnalysis')}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    {/* AI Opinion Block */}
                    {(analysis?.premium_content?.probability_of_growth_24h || analysis?.premium_content?.market_risk || analysis?.premium_content?.best_asset_today) && (
                      <>
                        <div className="bg-gradient-to-br from-purple-500/10 to-pink-500/10 border border-purple-500/30 p-6 rounded-lg">
                          <h4 className="font-semibold text-xl mb-4 text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-pink-400 flex items-center gap-2">
                            <Sparkles className="w-5 h-5 text-purple-400" />
                            {language === 'ru' ? 'Мнение AI' : 'AI Opinion'}
                          </h4>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            {analysis.premium_content.probability_of_growth_24h !== null && analysis.premium_content.probability_of_growth_24h !== undefined && (
                              <div className="bg-black/20 backdrop-blur-sm p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <TrendingUp className="w-5 h-5 text-green-500" />
                                  <h5 className="font-semibold text-gray-300 text-sm">
                                    {language === 'ru' ? 'Вероятность роста 24ч' : 'Probability of growth 24h'}
                                  </h5>
                                </div>
                                <p className="text-3xl font-bold text-green-400">
                                  {analysis.premium_content.probability_of_growth_24h}%
                                </p>
                              </div>
                            )}
                            {analysis.premium_content.market_risk && (
                              <div className="bg-black/20 backdrop-blur-sm p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <Shield className="w-5 h-5 text-yellow-500" />
                                  <h5 className="font-semibold text-gray-300 text-sm">
                                    {language === 'ru' ? 'Рыночный риск' : 'Market risk'}
                                  </h5>
                                </div>
                                <p className="text-2xl font-bold text-yellow-400 capitalize">
                                  {analysis.premium_content.market_risk}
                                </p>
                              </div>
                            )}
                            {analysis.premium_content.best_asset_today && (
                              <div className="bg-black/20 backdrop-blur-sm p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <Sparkles className="w-5 h-5 text-cyan-500" />
                                  <h5 className="font-semibold text-gray-300 text-sm">
                                    {language === 'ru' ? 'Лучший актив сегодня' : 'Best asset today'}
                                  </h5>
                                </div>
                                <p className="text-2xl font-bold text-cyan-400">
                                  {analysis.premium_content.best_asset_today}
                                </p>
                              </div>
                            )}
                          </div>
                        </div>
                        <Separator className="bg-gray-800" />
                      </>
                    )}

                    {/* Deep Context */}
                    {getLocalizedContent(analysis?.premium_content, 'context_analysis') && (
                      <>
                        <div>
                          <h4 className="font-semibold text-lg mb-3 text-gray-100">🔍 {t('newsDetail.deepContext')}:</h4>
                          <p className="text-gray-300 leading-relaxed whitespace-pre-wrap">
                            {getLocalizedContent(analysis.premium_content, 'context_analysis')}
                          </p>
                        </div>
                        <Separator className="bg-gray-800" />
                      </>
                    )}

                    {/* Market Connection */}
                    {getLocalizedContent(analysis?.premium_content, 'market_connection') && (
                      <>
                        <div>
                          <h4 className="font-semibold text-lg mb-3 text-gray-100">🔗 {t('newsDetail.marketConnection')}:</h4>
                          <p className="text-gray-300 leading-relaxed whitespace-pre-wrap">
                            {getLocalizedContent(analysis.premium_content, 'market_connection')}
                          </p>
                        </div>
                        <Separator className="bg-gray-800" />
                      </>
                    )}

                    {/* Bull/Bear Scenarios */}
                    {analysis?.premium_content && getLocalizedContent(analysis.premium_content, 'scenarios') && (
                      <>
                        <div>
                          <h4 className="font-semibold text-lg mb-4 text-gray-100">📊 {t('newsDetail.scenarios')}:</h4>
                          <div className="space-y-4">
                            {getLocalizedContent(analysis.premium_content, 'scenarios').bullish && (
                              <div className="bg-green-500/5 border border-green-500/20 p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <TrendingUp className="w-5 h-5 text-green-500" />
                                  <h5 className="font-semibold text-green-400">🐂 {t('newsDetail.bullishScenario')}</h5>
                                </div>
                                <p className="text-gray-300 leading-relaxed">
                                  {getLocalizedContent(analysis.premium_content, 'scenarios').bullish}
                                </p>
                              </div>
                            )}
                            {getLocalizedContent(analysis.premium_content, 'scenarios').bearish && (
                              <div className="bg-red-500/5 border border-red-500/20 p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <TrendingDown className="w-5 h-5 text-red-500" />
                                  <h5 className="font-semibold text-red-400">🐻 {t('newsDetail.bearishScenario')}</h5>
                                </div>
                                <p className="text-gray-300 leading-relaxed">
                                  {getLocalizedContent(analysis.premium_content, 'scenarios').bearish}
                                </p>
                              </div>
                            )}
                          </div>
                        </div>
                        <Separator className="bg-gray-800" />
                      </>
                    )}

                    {/* Price Analysis */}
                    {getLocalizedContent(analysis?.premium_content, 'price_analysis') && (
                      <>
                        <div>
                          <h4 className="font-semibold text-lg mb-3 text-gray-100">💰 {t('newsDetail.priceAnalysis')}:</h4>
                          <p className="text-gray-300 leading-relaxed whitespace-pre-wrap">
                            {getLocalizedContent(analysis.premium_content, 'price_analysis')}
                          </p>
                        </div>
                        <Separator className="bg-gray-800" />
                      </>
                    )}

                    {/* Timeframes */}
                    {analysis?.premium_content && getLocalizedContent(analysis.premium_content, 'timeframes') && (
                      <>
                        <div>
                          <h4 className="font-semibold text-lg mb-4 text-gray-100">⏰ {t('newsDetail.timeframes')}:</h4>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            {getLocalizedContent(analysis.premium_content, 'timeframes').short && (
                              <div className="bg-gray-800/50 p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <Clock className="w-4 h-4 text-cyan-400" />
                                  <h5 className="font-semibold text-gray-300 text-sm">{t('newsDetail.shortTerm')}</h5>
                                </div>
                                <p className="text-gray-400 text-sm leading-relaxed">
                                  {getLocalizedContent(analysis.premium_content, 'timeframes').short}
                                </p>
                              </div>
                            )}
                            {getLocalizedContent(analysis.premium_content, 'timeframes').medium && (
                              <div className="bg-gray-800/50 p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <Clock className="w-4 h-4 text-purple-400" />
                                  <h5 className="font-semibold text-gray-300 text-sm">{t('newsDetail.mediumTerm')}</h5>
                                </div>
                                <p className="text-gray-400 text-sm leading-relaxed">
                                  {getLocalizedContent(analysis.premium_content, 'timeframes').medium}
                                </p>
                              </div>
                            )}
                            {getLocalizedContent(analysis.premium_content, 'timeframes').long && (
                              <div className="bg-gray-800/50 p-4 rounded-lg">
                                <div className="flex items-center gap-2 mb-2">
                                  <Clock className="w-4 h-4 text-pink-400" />
                                  <h5 className="font-semibold text-gray-300 text-sm">{t('newsDetail.longTerm')}</h5>
                                </div>
                                <p className="text-gray-400 text-sm leading-relaxed">
                                  {getLocalizedContent(analysis.premium_content, 'timeframes').long}
                                </p>
                              </div>
                            )}
                          </div>
                        </div>
                        <Separator className="bg-gray-800" />
                      </>
                    )}

                    {/* Risks */}
                    {analysis?.premium_content && getLocalizedContent(analysis.premium_content, 'risks') && getLocalizedContent(analysis.premium_content, 'risks').length > 0 && (
                      <>
                        <div className="bg-yellow-500/5 border border-yellow-500/20 p-6 rounded-lg">
                          <h4 className="font-semibold text-lg mb-4 text-yellow-400 flex items-center gap-2">
                            ⚠️ {t('newsDetail.risks')}:
                          </h4>
                          <ul className="space-y-2">
                            {getLocalizedContent(analysis.premium_content, 'risks').map((risk, idx) => (
                              <li key={idx} className="text-gray-300 flex items-start gap-2">
                                <span className="text-yellow-500 mt-1">•</span>
                                <span>{risk}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                        <Separator className="bg-gray-800" />
                      </>
                    )}

                    {/* Disclaimer */}
                    {getLocalizedContent(analysis?.premium_content, 'disclaimer') && (
                      <div className="bg-gray-800/30 border border-gray-700 p-4 rounded-lg">
                        <p className="text-gray-500 text-sm italic">
                          ⚖️ {getLocalizedContent(analysis.premium_content, 'disclaimer')}
                        </p>
                      </div>
                    )}
                  </CardContent>
                </Card>
              )}
            </TabsContent>
          </Tabs>
        </>
      )}
      </div>

      {/* Floating Action Button for AI Analysis */}
      {analysisStatus === 'none' && showFloatingButton && (
        <button
          onClick={generateAnalysis}
          className="fixed bottom-8 right-8 z-50 group"
          aria-label="Generate AI Analysis"
        >
          <div className="relative">
            {/* Glow effect */}
            <div className="absolute inset-0 bg-gradient-to-r from-cyan-400 to-purple-500 rounded-full blur-xl opacity-60 group-hover:opacity-80 animate-pulse" />
            
            {/* Button */}
            <div className="relative bg-gradient-to-r from-cyan-500 to-purple-600 text-white px-6 py-4 rounded-full shadow-2xl flex items-center gap-3 hover:scale-110 transition-transform duration-300">
              <Sparkles className="w-6 h-6" />
              <span className="font-bold text-base whitespace-nowrap">
                {language === 'ru' ? 'AI Анализ' : 'AI Analysis'}
              </span>
            </div>
            
            {/* Pulse ring */}
            <div className="absolute inset-0 rounded-full border-2 border-cyan-400 animate-ping opacity-20" />
          </div>
        </button>
      )}

      {/* Floating Button when analysis is ready - Scroll to Analysis */}
      {analysisStatus === 'ready' && showFloatingButton && (
        <button
          onClick={scrollToAnalysis}
          className="fixed bottom-8 right-8 z-50 group"
          aria-label="View AI Analysis"
        >
          <div className="relative">
            {/* Glow effect */}
            <div className="absolute inset-0 bg-gradient-to-r from-green-400 to-cyan-500 rounded-full blur-xl opacity-60 group-hover:opacity-80" />
            
            {/* Button */}
            <div className="relative bg-gradient-to-r from-green-500 to-cyan-600 text-white px-6 py-4 rounded-full shadow-2xl flex items-center gap-3 hover:scale-110 transition-transform duration-300">
              <Sparkles className="w-6 h-6" />
              <span className="font-bold text-base whitespace-nowrap">
                {language === 'ru' ? 'Смотреть анализ' : 'View Analysis'}
              </span>
            </div>
          </div>
        </button>
      )}
    </div>
  );
};

export default NewsDetailPage;
