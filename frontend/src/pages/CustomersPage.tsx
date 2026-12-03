import React, { useEffect, useState } from 'react';
import { Search, UserCheck } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getErrorMessage } from '../lib/api';
import { KpiCard, LoadingState, PageHeader, RiskBadge, StatusPill, formatINR } from '../components/UI';

export const CustomersPage: React.FC<{ initialBehaviorMode?: boolean }> = ({ initialBehaviorMode = false }) => {
  const [customers, setCustomers] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string>('');
  const [behavior, setBehavior] = useState<any>(null);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadingBehavior, setLoadingBehavior] = useState(false);
  const [periodTab, setPeriodTab] = useState<'daily' | 'weekly' | 'monthly'>('daily');

  const loadCustomers = async () => {
    setLoading(true);
    try {
      const res = await api.get('/transactions/customers/', { params: search ? { search } : {} });
      const list = res.data.results || [];
      setCustomers(list);
      if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id);
      }
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCustomers();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoadingBehavior(true);
    api
      .get(`/transactions/customers/${selectedId}/behavior_analytics/`)
      .then((res) => setBehavior(res.data))
      .catch(() => setBehavior(null))
      .finally(() => setLoadingBehavior(false));
  }, [selectedId]);

  const spendingSeries =
    periodTab === 'daily'
      ? behavior?.daily_spending || []
      : periodTab === 'weekly'
      ? behavior?.weekly_spending || []
      : behavior?.monthly_spending || [];

  return (
    <div>
      <PageHeader
        title={initialBehaviorMode ? 'Customer Behavior Analytics' : 'Customer Risk Profiles'}
        description="Individual customer spending baselines, geographic & merchant preferences, and behavioral deviation tracking."
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Customer Directory */}
        <div className="lg:col-span-4 bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden flex flex-col max-h-[760px]">
          <div className="p-3.5 border-b border-slate-200">
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && loadCustomers()}
                  placeholder="Filter customer ID or name..."
                  className="w-full pl-8 pr-2.5 py-1.5 text-xs border border-slate-300 rounded-md"
                />
              </div>
              <button onClick={loadCustomers} className="px-3 py-1.5 bg-[#012371] text-white text-xs rounded-md">
                Find
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
            {loading ? (
              <LoadingState message="Loading customers..." />
            ) : (
              customers.map((c) => (
                <button
                  key={c.id}
                  onClick={() => setSelectedId(c.id)}
                  className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition-colors ${
                    selectedId === c.id ? 'bg-[#EEF4FF]/70 border-l-2 border-[#084AF3]' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-mono font-semibold text-slate-900">{c.customer_id}</span>
                    <RiskBadge level={c.risk_tier} />
                  </div>
                  <div className="text-xs text-slate-700 mt-0.5">{c.full_name}</div>
                  <div className="text-[11px] text-slate-500 mt-1 flex items-center justify-between">
                    <span>Avg: {formatINR(c.avg_transaction_amount)}</span>
                    <span>{c.total_transactions} tx</span>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Selected Customer Behavioral Analytics */}
        <div className="lg:col-span-8 space-y-5">
          {loadingBehavior ? (
            <LoadingState message="Computing customer behavioral baseline..." />
          ) : behavior ? (
            <>
              <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
                <div className="flex flex-wrap items-start justify-between gap-3 pb-4 border-b border-slate-100">
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="text-base font-semibold text-[#14161D]">{behavior.customer.full_name}</h2>
                      <RiskBadge level={behavior.customer.risk_tier} />
                      {behavior.customer.is_flagged && <StatusPill status="FLAGGED" />}
                    </div>
                    <p className="text-xs text-slate-500 mt-1">
                      ID: <span className="font-mono">{behavior.customer.customer_id}</span> • Home: {behavior.customer.home_location} • Account Age:{' '}
                      {behavior.customer.account_age_days} days
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4">
                  <KpiCard label="Avg Spend" value={formatINR(behavior.summary.avg_amount)} icon={<UserCheck className="w-4 h-4" />} accent="blue" />
                  <KpiCard label="Max Spend" value={formatINR(behavior.summary.max_amount)} icon={<UserCheck className="w-4 h-4" />} accent="amber" />
                  <KpiCard label="Min Spend" value={formatINR(behavior.summary.min_amount)} icon={<UserCheck className="w-4 h-4" />} accent="emerald" />
                  <KpiCard label="Tx Count" value={behavior.summary.total_count} icon={<UserCheck className="w-4 h-4" />} accent="slate" />
                </div>
              </div>

              <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-semibold text-[#14161D]">Spending Velocity &amp; Baseline Pattern</h3>
                    <p className="text-xs text-slate-500">Compare individual customer expenditure across time windows</p>
                  </div>
                  <div className="flex gap-1 bg-slate-100 p-0.5 rounded-md text-xs">
                    {(['daily', 'weekly', 'monthly'] as const).map((tab) => (
                      <button
                        key={tab}
                        onClick={() => setPeriodTab(tab)}
                        className={`px-2.5 py-1 rounded capitalize ${periodTab === tab ? 'bg-white shadow-sm font-medium text-[#084AF3]' : 'text-slate-600'}`}
                      >
                        {tab}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={spendingSeries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="period" tick={{ fontSize: 10, fill: '#64748B' }} />
                      <YAxis tick={{ fontSize: 10, fill: '#64748B' }} />
                      <Tooltip />
                      <Bar dataKey="total" name="Spend (INR)" fill="#084AF3" radius={[3, 3, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card text-xs">
                  <h4 className="font-semibold text-slate-800 mb-2.5">Preferred Locations &amp; Channels</h4>
                  <div className="space-y-2">
                    {behavior.location_distribution.map((l: any) => (
                      <div key={l.name} className="flex justify-between items-center py-1 border-b border-slate-100">
                        <span className="text-slate-700">{l.name}</span>
                        <span className="font-mono text-slate-900">{l.count} tx ({formatINR(l.volume)})</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card text-xs">
                  <h4 className="font-semibold text-slate-800 mb-2.5">Payment Method Distribution</h4>
                  <div className="space-y-2">
                    {behavior.payment_method_distribution.map((p: any) => (
                      <div key={p.name} className="flex justify-between items-center py-1 border-b border-slate-100">
                        <span className="text-slate-700">{p.name}</span>
                        <span className="font-mono text-slate-900">{p.count} tx ({formatINR(p.volume)})</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {behavior.unusual_transactions?.length > 0 && (
                <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card text-xs">
                  <h4 className="font-semibold text-slate-800 mb-2.5">Unusual Spending Deviations</h4>
                  <div className="space-y-2">
                    {behavior.unusual_transactions.map((u: any) => (
                      <div key={u.id} className="p-2.5 rounded border border-slate-200 flex items-center justify-between gap-2">
                        <div>
                          <div className="font-mono font-semibold text-slate-900">{u.transaction_id} • {u.origin_location}</div>
                          <div className="text-slate-500">{u.risk_assessment?.suspicious_indicators?.[0]}</div>
                        </div>
                        <div className="text-right">
                          <div className="font-mono font-bold text-slate-900">{formatINR(u.amount, u.currency)}</div>
                          <RiskBadge level={u.risk_level} score={u.fraud_risk_score} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
};

// Renders customer spending cadence and baseline deviation telemetry via Recharts
