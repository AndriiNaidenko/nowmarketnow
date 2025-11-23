import React from 'react';
import '@/App.css';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { HelmetProvider, Helmet } from 'react-helmet-async';
import { LanguageProvider, useLanguage } from '@/i18n/LanguageContext';
import { AuthProvider } from '@/contexts/AuthContext';
import TrackingProvider from '@/components/TrackingProvider';
import { FacebookPixel } from '@/components/FacebookPixel';
import Header from '@/components/Header';
import HomePage from '@/pages/HomePage';
import NewsDetailPage from '@/pages/NewsDetailPage';
import PremiumPage from '@/pages/PremiumPage';
import CryptoPaymentPage from '@/pages/CryptoPaymentPage';
import AdminPanel from '@/pages/AdminPanel';
import PaymentSuccessPage from '@/pages/PaymentSuccessPage';
import ArchivePage from '@/pages/ArchivePage';
import DebugUserPage from '@/pages/DebugUserPage';
import LoginPage from '@/pages/LoginPage';
import RegisterPage from '@/pages/RegisterPage';
import VerifyEmailPage from '@/pages/VerifyEmailPage';
import AdminUsersPage from '@/pages/AdminUsersPage';
import SetAdminTokenPage from '@/pages/SetAdminTokenPage';
import PreviousDaysTopPage from '@/pages/PreviousDaysTopPage';
import DailyTopPage from '@/pages/DailyTopPage';
import PremiumInsightsPage from '@/pages/PremiumInsightsPage';
import ForgotPasswordPage from '@/pages/ForgotPasswordPage';
import ResetPasswordPage from '@/pages/ResetPasswordPage';

function AppContent() {
  const { t } = useLanguage();
  
  return (
    <div className="App min-h-screen">
      {/* Global Meta Tags */}
      <Helmet>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#06b6d4" />
        <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
      </Helmet>
      
      <BrowserRouter>
        <FacebookPixel />
        <TrackingProvider>
          <Header />
          <main>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/news/:id" element={<NewsDetailPage />} />
              <Route path="/premium" element={<PremiumPage />} />
              <Route path="/crypto-payment/:paymentId" element={<CryptoPaymentPage />} />
              <Route path="/premium/success" element={<PaymentSuccessPage />} />
              <Route path="/admin" element={<AdminPanel />} />
              <Route path="/archive" element={<ArchivePage />} />
              <Route path="/debug-user" element={<DebugUserPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/verify-email" element={<VerifyEmailPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/admin/users" element={<AdminUsersPage />} />
              <Route path="/set-admin-token" element={<SetAdminTokenPage />} />
              <Route path="/previous-days-top" element={<PreviousDaysTopPage />} />
              <Route path="/daily-top" element={<DailyTopPage />} />
              <Route path="/premium-insights" element={<PremiumInsightsPage />} />
            </Routes>
          </main>
        </TrackingProvider>
        
        {/* Footer */}
        <footer className="border-t border-gray-800 mt-16 py-8">
          <div className="container mx-auto px-4 text-center text-gray-500 text-sm space-y-3">
            <p>{t('footer.copyright')}</p>
            <p className="text-xs">{t('footer.disclaimer')}</p>
            <p className="text-xs text-gray-600">{t('footer.affiliateDisclosure')}</p>
          </div>
        </footer>
      </BrowserRouter>
    </div>
  );
}

function App() {
  return (
    <HelmetProvider>
      <LanguageProvider>
        <AuthProvider>
          <AppContent />
        </AuthProvider>
      </LanguageProvider>
    </HelmetProvider>
  );
}

export default App;