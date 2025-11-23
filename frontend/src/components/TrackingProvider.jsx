import React, { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

const GA_TRACKING_ID = process.env.REACT_APP_GA_ID || '';

// Initialize Google Analytics
const initGA = () => {
  if (!GA_TRACKING_ID) {
    console.log('Google Analytics ID not set. Tracking disabled.');
    return;
  }

  // Load gtag.js script
  const script = document.createElement('script');
  script.async = true;
  script.src = `https://www.googletagmanager.com/gtag/js?id=${GA_TRACKING_ID}`;
  document.head.appendChild(script);

  // Initialize gtag
  window.dataLayer = window.dataLayer || [];
  function gtag() {
    window.dataLayer.push(arguments);
  }
  window.gtag = gtag;
  gtag('js', new Date());
  gtag('config', GA_TRACKING_ID, {
    page_path: window.location.pathname,
  });
};

// Track page view
const trackPageView = (path) => {
  if (!GA_TRACKING_ID || !window.gtag) return;
  
  window.gtag('config', GA_TRACKING_ID, {
    page_path: path,
  });
};

const TrackingProvider = ({ children }) => {
  const location = useLocation();

  // Initialize GA on mount
  useEffect(() => {
    initGA();
  }, []);

  // Track page views on route change
  useEffect(() => {
    trackPageView(location.pathname + location.search);
  }, [location]);

  return <>{children}</>;
};

export default TrackingProvider;
