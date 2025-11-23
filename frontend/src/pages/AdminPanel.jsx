import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Loader2, ArrowLeft } from 'lucide-react';
import { useLanguage } from '@/i18n/LanguageContext';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AdminPanel = () => {
  const navigate = useNavigate();
  const { t } = useLanguage();
  const [formData, setFormData] = useState({
    title: '',
    content: '',
    source_name: '',
    source_url: '',
    coins: '',
    image_url: ''
  });
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      const payload = {
        ...formData,
        coins: formData.coins.split(',').map(c => c.trim().toUpperCase()).filter(c => c)
      };
      await axios.post(`${API}/news/manual`, payload);
      navigate('/');
    } catch (error) {
      console.error('Error creating news:', error);
      alert(t('common.error'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl">
      <Link to="/" className="inline-flex items-center gap-2 text-cyan-400 hover:text-cyan-300 mb-6 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        {t('newsDetail.backToNews')}
      </Link>

      <Card className="bg-[#1a1a1f] border-gray-800">
        <CardHeader>
          <CardTitle className="text-2xl text-gray-100">{t('admin.title')}</CardTitle>
          <CardDescription className="text-gray-400">{t('admin.description')}</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <Label htmlFor="title" className="text-gray-200">{t('admin.titleField')} *</Label>
              <Input
                id="title"
                value={formData.title}
                onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                required
                className="bg-gray-900 border-gray-700 text-gray-100 mt-2"
                data-testid="title-input"
              />
            </div>

            <div>
              <Label htmlFor="content" className="text-gray-200">{t('admin.contentField')} *</Label>
              <Textarea
                id="content"
                value={formData.content}
                onChange={(e) => setFormData({ ...formData, content: e.target.value })}
                rows={10}
                required
                className="bg-gray-900 border-gray-700 text-gray-100 mt-2"
                data-testid="content-input"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="source_name" className="text-gray-200">{t('admin.sourceField')} *</Label>
                <Input
                  id="source_name"
                  value={formData.source_name}
                  onChange={(e) => setFormData({ ...formData, source_name: e.target.value })}
                  placeholder="CoinDesk, Cointelegraph..."
                  required
                  className="bg-gray-900 border-gray-700 text-gray-100 mt-2"
                />
              </div>
              <div>
                <Label htmlFor="source_url" className="text-gray-200">{t('admin.sourceUrlField')} *</Label>
                <Input
                  id="source_url"
                  type="url"
                  value={formData.source_url}
                  onChange={(e) => setFormData({ ...formData, source_url: e.target.value })}
                  placeholder="https://..."
                  required
                  className="bg-gray-900 border-gray-700 text-gray-100 mt-2"
                />
              </div>
            </div>

            <div>
              <Label htmlFor="coins" className="text-gray-200">{t('admin.coinsField')}</Label>
              <Input
                id="coins"
                value={formData.coins}
                onChange={(e) => setFormData({ ...formData, coins: e.target.value })}
                placeholder="BTC, ETH, SOL"
                className="bg-gray-900 border-gray-700 text-gray-100 mt-2"
              />
              <p className="text-xs text-gray-500 mt-1">{t('admin.coinsHint')}</p>
            </div>

            <div>
              <Label htmlFor="image_url" className="text-gray-200">{t('admin.imageUrlField')}</Label>
              <Input
                id="image_url"
                type="url"
                value={formData.image_url}
                onChange={(e) => setFormData({ ...formData, image_url: e.target.value })}
                placeholder="https://..."
                className="bg-gray-900 border-gray-700 text-gray-100 mt-2"
              />
            </div>

            <div className="flex gap-3 pt-4">
              <Button
                type="submit"
                disabled={submitting}
                className="flex-1 btn-neon"
                data-testid="submit-news-btn"
              >
                {submitting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin mr-2" />
                    {t('admin.submitting')}
                  </>
                ) : (
                  t('admin.submitButton')
                )}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate('/')}
                className="border-gray-700 text-gray-300 hover:border-cyan-500"
              >
                {t('admin.cancelButton')}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};

export default AdminPanel;
