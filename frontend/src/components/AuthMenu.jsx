import React, { useState, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { User, LogOut, Crown, ChevronDown } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/i18n/LanguageContext';
import { Button } from '@/components/ui/button';

const AuthMenu = () => {
  const { isAuthenticated, user, logout } = useAuth();
  const { t } = useLanguage();
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef(null);

  // Close menu when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  if (!isAuthenticated) {
    return (
      <div className="flex items-center gap-3">
        <Link to="/login">
          <Button variant="ghost" size="sm" className="text-sm">
            {t('auth.login.submitButton')}
          </Button>
        </Link>
        <Link to="/register">
          <Button size="sm" className="text-sm bg-gradient-to-r from-cyan-500 to-purple-500">
            {t('auth.register.registerButton')}
          </Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="relative" ref={menuRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-gray-800 transition-colors"
      >
        <div className="w-8 h-8 rounded-full bg-gradient-to-r from-cyan-500 to-purple-500 flex items-center justify-center">
          <User className="w-4 h-4 text-white" />
        </div>
        <span className="text-sm font-medium hidden md:block">
          {user?.email?.split('@')[0]}
        </span>
        {user?.is_premium && (
          <Crown className="w-4 h-4 text-yellow-400" />
        )}
        <ChevronDown className={`w-4 h-4 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-2 w-64 bg-gray-800 border border-gray-700 rounded-lg shadow-xl overflow-hidden z-50">
          <div className="px-4 py-3 border-b border-gray-700">
            <p className="text-sm font-medium">{user?.email}</p>
            <p className="text-xs text-gray-400 mt-1">
              {user?.is_premium ? (
                <span className="text-yellow-400 flex items-center gap-1">
                  <Crown className="w-3 h-3" />
                  Premium активен
                </span>
              ) : (
                'Базовый аккаунт'
              )}
            </p>
          </div>

          <div className="py-2">
            {user?.is_admin && (
              <Link
                to="/admin/users"
                className="block px-4 py-2 text-sm hover:bg-gray-700 transition-colors"
                onClick={() => setIsOpen(false)}
              >
                <div className="flex items-center gap-2">
                  <User className="w-4 h-4 text-cyan-400" />
                  Управление пользователями
                </div>
              </Link>
            )}

            {!user?.is_premium && (
              <Link
                to="/premium"
                className="block px-4 py-2 text-sm hover:bg-gray-700 transition-colors"
                onClick={() => setIsOpen(false)}
              >
                <div className="flex items-center gap-2">
                  <Crown className="w-4 h-4 text-purple-400" />
                  Получить Premium
                </div>
              </Link>
            )}

            <button
              onClick={() => {
                logout();
                setIsOpen(false);
              }}
              className="w-full text-left px-4 py-2 text-sm hover:bg-gray-700 transition-colors text-red-400"
            >
              <div className="flex items-center gap-2">
                <LogOut className="w-4 h-4" />
                Выйти
              </div>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default AuthMenu;
