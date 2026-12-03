import React from 'react';
import { ChevronLeft, ChevronRight, Loader2, X } from 'lucide-react';

export const RiskBadge: React.FC<{ level: string; score?: number }> = ({ level, score }) => {
  const styles: Record<string, string> = {
    LOW: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    MEDIUM: 'bg-amber-50 text-amber-700 border-amber-200',
    HIGH: 'bg-orange-50 text-orange-700 border-orange-200',
    CRITICAL: 'bg-red-50 text-red-700 border-red-200',
  };
  const cls = styles[level?.toUpperCase()] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-xs font-medium rounded border tabular-nums ${cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${
        level === 'CRITICAL' ? 'bg-red-600' : level === 'HIGH' ? 'bg-orange-500' : level === 'MEDIUM' ? 'bg-amber-500' : 'bg-emerald-600'
      }`} />
      {level}
      {score !== undefined && <span className="font-mono font-semibold">({score.toFixed(0)})</span>}
    </span>
  );
};

export const StatusPill: React.FC<{ status: string }> = ({ status }) => {
  const s = (status || '').toUpperCase();
  let cls = 'bg-slate-100 text-slate-700 border-slate-200';
  if (['COMPLETED', 'ACTIVE', 'RESOLVED', 'APPROVED', 'LEGITIMATE', 'LEGITIMATE_TRANSACTION', 'HEALTHY', 'SUCCESS'].includes(s)) {
    cls = 'bg-emerald-50 text-emerald-700 border-emerald-200';
  } else if (['PENDING', 'ASSIGNED', 'UNDER_INVESTIGATION', 'PROCESSING', 'ONBOARDING', 'REVIEWED'].includes(s)) {
    cls = 'bg-blue-50 text-blue-700 border-blue-200';
  } else if (['ESCALATED', 'ESCALATED_COMPLIANCE', 'PARTIAL', 'INCONCLUSIVE', 'SUSPICIOUS'].includes(s)) {
    cls = 'bg-amber-50 text-amber-700 border-amber-200';
  } else if (['FLAGGED', 'BLOCKED', 'CONFIRMED_FRAUD', 'FAILED', 'REJECTED', 'SUSPENDED', 'SAR_FILED'].includes(s)) {
    cls = 'bg-red-50 text-red-700 border-red-200';
  }
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-[11px] font-medium rounded border tracking-wide ${cls}`}>
      {s.replace(/_/g, ' ')}
    </span>
  );
};

export const KpiCard: React.FC<{
  label: string;
  value: string | number;
  sublabel?: string;
  icon: React.ReactNode;
  accent?: 'blue' | 'red' | 'amber' | 'emerald' | 'slate';
}> = ({ label, value, sublabel, icon, accent = 'blue' }) => {
  const iconBg: Record<string, string> = {
    blue: 'bg-[#EEF4FF] text-[#084AF3]',
    red: 'bg-red-50 text-red-600',
    amber: 'bg-amber-50 text-amber-600',
    emerald: 'bg-emerald-50 text-emerald-600',
    slate: 'bg-slate-100 text-slate-700',
  };

  return (
    <div className="bg-white border border-slate-200/90 rounded-lg p-4 shadow-card">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{label}</p>
          <p className="mt-1.5 text-2xl font-semibold text-[#14161D] tabular-nums font-display">{value}</p>
          {sublabel && <p className="mt-1 text-xs text-slate-500">{sublabel}</p>}
        </div>
        <div className={`p-2 rounded-md ${iconBg[accent]}`}>{icon}</div>
      </div>
    </div>
  );
};

export const PageHeader: React.FC<{
  title: string;
  description?: string;
  actions?: React.ReactNode;
}> = ({ title, description, actions }) => (
  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-5 pb-4 border-b border-slate-200">
    <div>
      <h1 className="text-xl font-semibold text-[#14161D] tracking-tight">{title}</h1>
      {description && <p className="text-sm text-slate-500 mt-0.5">{description}</p>}
    </div>
    {actions && <div className="flex items-center gap-2 flex-wrap">{actions}</div>}
  </div>
);

export const LoadingState: React.FC<{ message?: string }> = ({ message = 'Loading operational data...' }) => (
  <div className="flex items-center justify-center py-16 text-slate-500 gap-2.5">
    <Loader2 className="w-5 h-5 animate-spin text-[#084AF3]" />
    <span className="text-sm font-medium">{message}</span>
  </div>
);

export const EmptyState: React.FC<{ title: string; subtitle: string; icon?: React.ReactNode }> = ({
  title,
  subtitle,
  icon,
}) => (
  <div className="text-center py-14 px-6 bg-white border border-slate-200 rounded-lg">
    {icon && <div className="mx-auto w-10 h-10 rounded-full bg-slate-100 text-slate-500 flex items-center justify-center mb-3">{icon}</div>}
    <h3 className="text-sm font-semibold text-slate-800">{title}</h3>
    <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">{subtitle}</p>
  </div>
);

export const Modal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  maxWidth?: string;
  children: React.ReactNode;
}> = ({ open, onClose, title, maxWidth = 'max-w-2xl', children }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4 overflow-y-auto">
      <div className={`bg-white border border-slate-200 rounded-lg shadow-elevated w-full ${maxWidth} max-h-[90vh] flex flex-col`}>
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-200">
          <h3 className="text-base font-semibold text-[#14161D]">{title}</h3>
          <button
            onClick={onClose}
            className="p-1 text-slate-400 hover:text-slate-700 rounded hover:bg-slate-100"
            aria-label="Close"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
};

export const Pagination: React.FC<{
  page: number;
  totalCount: number;
  pageSize?: number;
  onPageChange: (p: number) => void;
}> = ({ page, totalCount, pageSize = 25, onPageChange }) => {
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));
  if (totalCount <= pageSize) return null;
  return (
    <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200 bg-slate-50/60 text-xs text-slate-600">
      <span className="tabular-nums">
        Showing page <strong>{page}</strong> of <strong>{totalPages}</strong> ({totalCount.toLocaleString()} records)
      </span>
      <div className="flex items-center gap-1.5">
        <button
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-200 rounded bg-white hover:bg-slate-50 disabled:opacity-40"
        >
          <ChevronLeft className="w-3.5 h-3.5" /> Prev
        </button>
        <button
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-200 rounded bg-white hover:bg-slate-50 disabled:opacity-40"
        >
          Next <ChevronRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};

export function formatINR(value: number | string, currency = 'INR'): string {
  const num = typeof value === 'string' ? parseFloat(value) : value;
  if (Number.isNaN(num)) return '—';
  const symbol = currency === 'INR' ? '₹' : currency === 'USD' ? '$' : `${currency} `;
  return `${symbol}${num.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

// Enterprise UI primitives: zero emojis, crisp 1px borders, tabular numbers
