import React, { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

const SetAdminTokenPage = () => {
  const navigate = useNavigate();

  useEffect(() => {
    // Set admin token (Fixed JWT_SECRET issue)
    const token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiOWExZjVmY2YtMmM5Yy00YmY2LWFiOWQtNTkzNWEwMjU4ODgyIiwiZW1haWwiOiJhbmR5YW5kcmV3MjY5ODExQGdtYWlsLmNvbSIsImV4cCI6MTc2NTk4NzMxOC4zNjEzNywiaWF0IjoxNzYzMzk1MzE4LjM2MTM4fQ.4OTO-2vwlRVwceOZzCWxOopZv-_1nnbylCe-mpvFxT8';
    
    localStorage.setItem('auth_token', token);
    
    // Redirect to homepage (will auto-load user)
    setTimeout(() => {
      window.location.href = '/';
    }, 500);
  }, []);

  return (
    <div className="container mx-auto px-4 py-16 text-center">
      <h1 className="text-2xl font-bold mb-4">Настройка админ доступа...</h1>
      <p className="text-gray-400">Перенаправление на админ-панель</p>
    </div>
  );
};

export default SetAdminTokenPage;
