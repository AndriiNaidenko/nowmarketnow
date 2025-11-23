import React from 'react';
import { useLanguage } from '@/i18n/LanguageContext';

const FilterBar = ({ activeFilter, onFilterChange }) => {
  const { t } = useLanguage();
  
  const filters = [
    { id: 'all', labelKey: 'filters.all', icon: '🌐' },
    { id: 'BTC', labelKey: 'filters.bitcoin', icon: '₿' },
    { id: 'ETH', labelKey: 'filters.ethereum', icon: 'Ξ' },
    { id: 'SOL', labelKey: 'filters.solana', icon: '◎' },
    { id: 'XRP', labelKey: 'filters.ripple', icon: '✕' },
    { id: 'ETF', labelKey: 'filters.etf', icon: '📊' },
    { id: 'DEFI', labelKey: 'filters.defi', icon: '🔗' },
    { id: 'REGULATION', labelKey: 'filters.regulations', icon: '⚖️' },
  ];

  return (
    <div className="py-4 border-b border-gray-800">
      <div className="container mx-auto px-4">
        <div className="flex items-center gap-3 overflow-x-auto scrollbar-hide pb-2">
          <span className="text-sm text-gray-400 whitespace-nowrap">{t('home.filter')}:</span>
          {filters.map((filter) => (
            <button
              key={filter.id}
              onClick={() => onFilterChange(filter.id)}
              className={`filter-btn flex items-center gap-2 ${
                activeFilter === filter.id ? 'active' : ''
              }`}
            >
              <span>{filter.icon}</span>
              <span className="text-sm font-medium">{t(filter.labelKey)}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

export default FilterBar;
