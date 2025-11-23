import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { getUserId, checkPremiumStatus, apiClient } from '@/utils/api';
import { RefreshCw, Loader2, CheckCircle, XCircle } from 'lucide-react';

const DebugUserPage = () => {
  const [userId, setUserId] = useState(null);
  const [premiumStatus, setPremiumStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activating, setActivating] = useState(false);
  const [allUsers, setAllUsers] = useState([]);

  useEffect(() => {
    loadUserData();
  }, []);

  const loadUserData = async () => {
    setLoading(true);
    try {
      const id = getUserId();
      setUserId(id);

      if (id) {
        const status = await checkPremiumStatus();
        setPremiumStatus(status);
      }

      // Load all users from debug endpoint
      const response = await apiClient.get('/debug/users');
      setAllUsers(response.data.users || []);
    } catch (error) {
      console.error('Error loading user data:', error);
    } finally {
      setLoading(false);
    }
  };

  const activatePremium = async () => {
    if (!userId) {
      alert('User ID не найден');
      return;
    }

    setActivating(true);
    try {
      const response = await apiClient.post(`/debug/activate-premium?user_id=${userId}&days=30`);
      
      if (response.data.success) {
        alert('✓ Премиум подписка активирована на 30 дней!');
        await loadUserData();
        // Reload page to update premium status globally
        setTimeout(() => window.location.reload(), 1000);
      } else {
        alert('Ошибка активации: ' + response.data.error);
      }
    } catch (error) {
      console.error('Error activating premium:', error);
      alert('Ошибка активации');
    } finally {
      setActivating(false);
    }
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <Card className="max-w-4xl mx-auto">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <span>🔧 Debug: User Status</span>
            <Button
              variant="outline"
              size="sm"
              onClick={loadUserData}
              disabled={loading}
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <RefreshCw className="w-4 h-4" />
              )}
            </Button>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Current User */}
          <div className="bg-gray-50 rounded-lg p-4">
            <h3 className="font-semibold mb-3">Текущий пользователь</h3>
            
            <div className="space-y-2 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-gray-600">User ID (cookie):</span>
                <code className="bg-white px-2 py-1 rounded font-mono text-xs">
                  {userId || 'не установлен'}
                </code>
              </div>

              {premiumStatus && (
                <>
                  <div className="flex items-center justify-between">
                    <span className="text-gray-600">Premium статус:</span>
                    <div className="flex items-center gap-2">
                      {premiumStatus.is_premium ? (
                        <>
                          <CheckCircle className="w-4 h-4 text-green-500" />
                          <span className="text-green-600 font-medium">Активен</span>
                        </>
                      ) : (
                        <>
                          <XCircle className="w-4 h-4 text-gray-400" />
                          <span className="text-gray-600">Не активен</span>
                        </>
                      )}
                    </div>
                  </div>

                  {premiumStatus.premium_until && (
                    <div className="flex items-center justify-between">
                      <span className="text-gray-600">Действует до:</span>
                      <span className="font-mono text-xs">
                        {new Date(premiumStatus.premium_until).toLocaleString('ru-RU')}
                      </span>
                    </div>
                  )}
                </>
              )}
            </div>

            {userId && !premiumStatus?.is_premium && (
              <Button
                onClick={activatePremium}
                disabled={activating}
                className="w-full mt-4"
              >
                {activating ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin mr-2" />
                    Активация...
                  </>
                ) : (
                  '✨ Активировать Premium на 30 дней'
                )}
              </Button>
            )}
          </div>

          {/* All Users in Database */}
          <div className="bg-blue-50 rounded-lg p-4">
            <h3 className="font-semibold mb-3">
              Все пользователи в базе данных ({allUsers.length})
            </h3>
            
            {allUsers.length === 0 ? (
              <p className="text-sm text-gray-600">
                База данных пуста. Webhook от Monobank еще не сработал.
              </p>
            ) : (
              <div className="space-y-3">
                {allUsers.map((user, idx) => (
                  <div key={idx} className="bg-white rounded p-3 text-xs">
                    <div className="flex items-center justify-between mb-2">
                      <code className="font-mono">{user.user_id}</code>
                      {user.is_premium && (
                        <span className="text-green-600 font-medium">Premium</span>
                      )}
                    </div>
                    {user.premium_until && (
                      <div className="text-gray-500">
                        До: {new Date(user.premium_until).toLocaleString('ru-RU')}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Instructions */}
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <h3 className="font-semibold mb-2 text-yellow-800">
              📋 Инструкции
            </h3>
            <ul className="text-sm text-yellow-700 space-y-1">
              <li>1. Если User ID не установлен - откройте главную страницу сначала</li>
              <li>2. Если оплатили, но webhook не сработал - используйте кнопку активации</li>
              <li>3. После активации страница перезагрузится автоматически</li>
              <li>4. Эта страница только для отладки и будет удалена позже</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default DebugUserPage;
