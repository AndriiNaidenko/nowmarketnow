import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Users, Crown, Mail, CheckCircle, XCircle, Loader2, RefreshCw } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { apiClient } from '@/utils/api';
import SEO from '@/components/SEO';

const AdminUsersPage = () => {
  const navigate = useNavigate();
  const { user, isAuthenticated } = useAuth();
  
  const [users, setUsers] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [processingUserId, setProcessingUserId] = useState(null);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
    
    loadUsers();
  }, [isAuthenticated, navigate]);

  const loadUsers = async () => {
    setLoading(true);
    setError('');
    
    try {
      const token = localStorage.getItem('auth_token');
      const response = await apiClient.get('/admin/users', {
        headers: { Authorization: `Bearer ${token}` }
      });

      if (response.data.success) {
        setUsers(response.data.users);
        setStats({
          total: response.data.total_users,
          verified: response.data.verified_users,
          premium: response.data.premium_users
        });
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || 'Ошибка загрузки данных';
      setError(errorMsg);
      
      if (err.response?.status === 403) {
        setTimeout(() => navigate('/'), 2000);
      }
    } finally {
      setLoading(false);
    }
  };

  const togglePremium = async (userId) => {
    setProcessingUserId(userId);
    
    try {
      const token = localStorage.getItem('auth_token');
      const response = await apiClient.post(
        `/admin/users/${userId}/toggle-premium`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (response.data.success) {
        // Reload users
        await loadUsers();
      }
    } catch (err) {
      alert(err.response?.data?.detail || 'Ошибка изменения статуса');
    } finally {
      setProcessingUserId(null);
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleDateString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-16">
        <div className="flex items-center justify-center">
          <Loader2 className="w-8 h-8 animate-spin text-cyan-400" />
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title="Админ-панель | Market Now"
        description="Управление пользователями"
      />

      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-3">
            <Users className="w-8 h-8 text-cyan-400" />
            <h1 className="text-3xl font-bold">Управление пользователями</h1>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={loadUsers}
            disabled={loading}
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Обновить
          </Button>
        </div>

        {error && (
          <Alert variant="destructive" className="mb-6">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Stats */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-400">Всего пользователей</p>
                    <p className="text-3xl font-bold text-cyan-400">{stats.total}</p>
                  </div>
                  <Users className="w-12 h-12 text-gray-600" />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-400">Подтверждены</p>
                    <p className="text-3xl font-bold text-green-400">{stats.verified}</p>
                  </div>
                  <CheckCircle className="w-12 h-12 text-gray-600" />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-400">Premium подписки</p>
                    <p className="text-3xl font-bold text-purple-400">{stats.premium}</p>
                  </div>
                  <Crown className="w-12 h-12 text-gray-600" />
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Users Table */}
        <Card>
          <CardHeader>
            <CardTitle>Список пользователей</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-700">
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-400">Email</th>
                    <th className="text-center py-3 px-4 text-sm font-medium text-gray-400">Статус</th>
                    <th className="text-center py-3 px-4 text-sm font-medium text-gray-400">Premium</th>
                    <th className="text-center py-3 px-4 text-sm font-medium text-gray-400">Дата регистрации</th>
                    <th className="text-center py-3 px-4 text-sm font-medium text-gray-400">Действия</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user) => (
                    <tr key={user.id} className="border-b border-gray-800 hover:bg-gray-800/50">
                      <td className="py-4 px-4">
                        <div className="flex items-center gap-2">
                          <Mail className="w-4 h-4 text-gray-400" />
                          <span className="font-mono text-sm">{user.email}</span>
                          {user.is_admin && (
                            <Badge variant="outline" className="text-xs bg-red-500/10 text-red-400 border-red-500/20">
                              Admin
                            </Badge>
                          )}
                        </div>
                      </td>
                      
                      <td className="py-4 px-4 text-center">
                        {user.email_verified ? (
                          <Badge variant="outline" className="bg-green-500/10 text-green-400 border-green-500/20">
                            <CheckCircle className="w-3 h-3 mr-1" />
                            Подтвержден
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="bg-gray-500/10 text-gray-400 border-gray-500/20">
                            <XCircle className="w-3 h-3 mr-1" />
                            Не подтвержден
                          </Badge>
                        )}
                      </td>
                      
                      <td className="py-4 px-4 text-center">
                        {user.is_premium ? (
                          <div className="space-y-1">
                            <Badge variant="outline" className="bg-purple-500/10 text-purple-400 border-purple-500/20">
                              <Crown className="w-3 h-3 mr-1" />
                              Активен
                            </Badge>
                            {user.premium_until && (
                              <p className="text-xs text-gray-500">
                                до {formatDate(user.premium_until)}
                              </p>
                            )}
                          </div>
                        ) : (
                          <Badge variant="outline" className="bg-gray-500/10 text-gray-400 border-gray-500/20">
                            Нет
                          </Badge>
                        )}
                      </td>
                      
                      <td className="py-4 px-4 text-center text-sm text-gray-400">
                        {formatDate(user.created_at)}
                      </td>
                      
                      <td className="py-4 px-4 text-center">
                        <Button
                          size="sm"
                          variant={user.is_premium ? "destructive" : "default"}
                          onClick={() => togglePremium(user.id)}
                          disabled={processingUserId === user.id}
                        >
                          {processingUserId === user.id ? (
                            <Loader2 className="w-4 h-4 animate-spin" />
                          ) : user.is_premium ? (
                            'Отключить Premium'
                          ) : (
                            'Активировать Premium'
                          )}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {users.length === 0 && (
                <div className="text-center py-12 text-gray-400">
                  <Users className="w-16 h-16 mx-auto mb-4 opacity-50" />
                  <p>Нет зарегистрированных пользователей</p>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default AdminUsersPage;
