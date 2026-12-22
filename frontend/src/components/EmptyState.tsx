import React from 'react';
import { AlertCircle, Database, RefreshCw } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
  variant?: 'empty' | 'error' | 'blocked';
  onRetry?: () => void;
  action?: React.ReactNode;
}

export function EmptyState({
  title,
  description,
  variant = 'empty',
  onRetry,
  action,
}: EmptyStateProps) {
  const accent =
    variant === 'error' ? '#D94B49' : variant === 'blocked' ? '#F07836' : '#315FEA';
  const Icon = variant === 'empty' ? Database : AlertCircle;

  return (
    <div className="gw-card p-8 lg:p-10 text-center flex flex-col items-center justify-center">
      <div
        className="flex h-12 w-12 items-center justify-center rounded-[12px] text-white mb-4"
        style={{ backgroundColor: accent }}
      >
        <Icon className="h-6 w-6" strokeWidth={2} />
      </div>
      <h3 className="text-[20px] font-semibold text-[#202522]">{title}</h3>
      <p className="mt-2 max-w-[540px] text-[14px] leading-relaxed text-[#73766F]">
        {description}
      </p>
      <div className="mt-5 flex items-center gap-3">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex items-center gap-2 rounded-[10px] px-4 py-2 text-[13px] font-medium text-white cursor-pointer hover:opacity-90 transition-opacity"
            style={{ backgroundColor: '#202522' }}
          >
            <RefreshCw className="h-4 w-4" />
            Retry
          </button>
        )}
        {action}
      </div>
    </div>
  );
}

export function LoadingPanel({ label = 'Loading live backend data…' }: { label?: string }) {
  return (
    <div className="gw-card p-8 lg:p-12 flex flex-col items-center justify-center gap-3">
      <div className="h-8 w-8 rounded-full border-[3px] border-[#DDDCD3] border-t-[#315FEA] animate-spin" />
      <p className="font-mono text-[12px] uppercase tracking-[0.06em] text-[#73766F]">
        {label}
      </p>
    </div>
  );
}
