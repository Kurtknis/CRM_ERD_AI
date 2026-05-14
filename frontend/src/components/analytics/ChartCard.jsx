/**
 * Enterprise Chart Card Component
 * Reusable card with loading states and consistent styling
 */

import React from 'react';

const ChartCard = ({ 
  title, 
  children, 
  loading = false, 
  icon: Icon,
  className = '',
  actions = null 
}) => {
  if (loading) {
    return (
      <div className={`rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-950 ${className}`}>
        {/* Header skeleton */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            {Icon && (
              <div className="w-8 h-8 bg-gray-200 dark:bg-gray-700 rounded-lg animate-pulse"></div>
            )}
            <div className="h-6 w-32 bg-gray-200 dark:bg-gray-700 rounded animate-pulse"></div>
          </div>
          {actions && (
            <div className="h-8 w-20 bg-gray-200 dark:bg-gray-700 rounded animate-pulse"></div>
          )}
        </div>
        
        {/* Chart skeleton */}
        <div className="h-64 animate-pulse rounded-xl bg-slate-100 dark:bg-slate-900"></div>
      </div>
    );
  }

  return (
    <div className={`rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md dark:border-slate-800 dark:bg-slate-950 ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          {Icon && (
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 dark:bg-slate-900">
              <Icon className="h-5 w-5 text-slate-700 dark:text-slate-300" />
            </div>
          )}
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            {title}
          </h3>
        </div>
        {actions && <div>{actions}</div>}
      </div>
      
      {/* Chart content */}
      <div className="min-h-[200px]">
        {children}
      </div>
    </div>
  );
};

export default ChartCard;
