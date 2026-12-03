import React, { useEffect, useState } from 'react';
import { Eye, Filter, Plus, RefreshCw, Search } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import { PaginatedResponse, TransactionRecord } from '../types';
import {
  EmptyState,
  LoadingState,
  Modal,
  PageHeader,
  Pagination,
  RiskBadge,
  StatusPill,
  formatINR,
} from '../components/UI';

export const TransactionsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const [rows, setRows] = useState<TransactionRecord[]>([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<TransactionRecord | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  // Filters
  const [search, setSearch] = useState('');
  const [riskLevel, setRiskLevel] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [txType, setTxType] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('');
  const [location, setLocation] = useState('');
  const [minAmount, setMinAmount] = useState('');
  const [maxAmount, setMaxAmount] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  // New live transaction form
  const [newTx, setNewTx] = useState({
    transaction_id: `TXN-LIVE-${Math.floor(10000 + Math.random() * 90000)}`,
    customer_id: 'APX-1001',
    amount: '75000',
    currency: 'INR',
    transaction_type: 'INTERNATIONAL_TRANSFER',
    payment_method: 'WIRE',
    merchant_category: 'CRYPTO_EXCHANGE',
    merchant_name: 'Offshore Vault',
    origin_location: 'Bucharest, RO',
    destination_location: 'Cayman Islands, KY',
    device_id: 'DEV-UNFAMILIAR-99',
  });

  const loadTransactions = async (targetPage = page) => {
    setLoading(true);
    setError('');
    try {
      const params: Record<string, string | number> = { page: targetPage };
      if (search) params.search = search;
      if (riskLevel) params.risk_level = riskLevel;
      if (statusFilter) params.status = statusFilter;
      if (txType) params.transaction_type = txType;
      if (paymentMethod) params.payment_method = paymentMethod;
      if (location) params.location = location;
      if (minAmount) params.min_amount = minAmount;
      if (maxAmount) params.max_amount = maxAmount;
      if (dateFrom) params.date_from = `${dateFrom}T00:00:00`;
      if (dateTo) params.date_to = `${dateTo}T23:59:59`;

      const res = await api.get<PaginatedResponse<TransactionRecord>>('/transactions/records/', { params });
      setRows(res.data.results);
      setCount(res.data.count);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTransactions(1);
  }, [riskLevel, statusFilter, txType, paymentMethod]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    loadTransactions(1);
  };

  const handleCreateLiveTx = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const res = await api.post<TransactionRecord>('/transactions/records/', newTx);
      setCreateOpen(false);
      setSelected(res.data);
      setNewTx({ ...newTx, transaction_id: `TXN-LIVE-${Math.floor(10000 + Math.random() * 90000)}` });
      loadTransactions(1);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRescore = async (id: string) => {
    try {
      const res = await api.post<TransactionRecord>(`/transactions/records/${id}/rescore/`);
      setSelected(res.data);
      loadTransactions(page);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Transaction Monitoring Ledger"
        description="Searchable, filterable financial transaction records with real-time risk scoring and explainable attributions."
        actions={
          hasPermission('transactions.import') && (
            <button
              onClick={() => setCreateOpen(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-xs font-medium rounded-md"
            >
              <Plus className="w-4 h-4" /> Score New Transaction
            </button>
          )
        }
      />

      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}

      {/* Filter Bar */}
      <form onSubmit={handleSearchSubmit} className="bg-white border border-slate-200 rounded-lg p-4 mb-5 shadow-card space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="relative lg:col-span-2">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search Tx ID, Customer ID, Merchant..."
              className="w-full pl-9 pr-3 py-1.5 text-xs border border-slate-300 rounded-md"
            />
          </div>
          <select value={riskLevel} onChange={(e) => setRiskLevel(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md">
            <option value="">All Risk Levels</option>
            <option value="LOW">Low Risk (0–29)</option>
            <option value="MEDIUM">Medium Risk (30–59)</option>
            <option value="HIGH">High Risk (60–79)</option>
            <option value="CRITICAL">Critical Risk (80–100)</option>
          </select>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md">
            <option value="">All Statuses</option>
            <option value="COMPLETED">Completed</option>
            <option value="FLAGGED">Flagged</option>
            <option value="BLOCKED">Blocked</option>
            <option value="FAILED">Failed</option>
          </select>
          <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md">
            <option value="">All Payment Methods</option>
            <option value="UPI">UPI</option>
            <option value="CREDIT_CARD">Credit Card</option>
            <option value="DEBIT_CARD">Debit Card</option>
            <option value="NET_BANKING">Net Banking</option>
            <option value="WIRE">Wire</option>
          </select>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 items-center">
          <input type="text" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Location (e.g. Mumbai)" className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md" />
          <input type="number" value={minAmount} onChange={(e) => setMinAmount(e.target.value)} placeholder="Min Amount" className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md" />
          <input type="number" value={maxAmount} onChange={(e) => setMaxAmount(e.target.value)} placeholder="Max Amount" className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md" />
          <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md" />
          <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md" />
          <button type="submit" className="inline-flex items-center justify-center gap-1.5 px-3 py-1.5 bg-[#012371] text-white text-xs font-medium rounded-md hover:bg-[#084AF3]">
            <Filter className="w-3.5 h-3.5" /> Apply Filters
          </button>
        </div>
      </form>

      {/* Data Table */}
      <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
        {loading ? (
          <LoadingState />
        ) : rows.length === 0 ? (
          <EmptyState title="No matching transactions" subtitle="Adjust your search filters or import a transaction dataset." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                  <th className="px-4 py-3 font-semibold">Transaction ID</th>
                  <th className="px-4 py-3 font-semibold">Customer</th>
                  <th className="px-4 py-3 font-semibold text-right">Amount</th>
                  <th className="px-4 py-3 font-semibold">Type / Method</th>
                  <th className="px-4 py-3 font-semibold">Origin</th>
                  <th className="px-4 py-3 font-semibold">Timestamp</th>
                  <th className="px-4 py-3 font-semibold">Risk Score</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold text-right">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((tx) => (
                  <tr key={tx.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-4 py-3">
                      <div className="font-mono font-semibold text-slate-900">{tx.transaction_id}</div>
                      {tx.is_synthetic && <span className="text-[10px] text-amber-700 bg-amber-50 px-1.5 py-0.5 rounded border border-amber-200">Synthetic</span>}
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{tx.customer_code}</div>
                      <div className="text-[11px] text-slate-500">Avg {formatINR(tx.customer_historical_avg, tx.currency)}</div>
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-semibold text-slate-900 tabular-nums">
                      {formatINR(tx.amount, tx.currency)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="text-slate-800">{tx.transaction_type.replace(/_/g, ' ')}</div>
                      <div className="text-[11px] text-slate-500">{tx.payment_method} • {tx.merchant_category}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{tx.origin_location}</td>
                    <td className="px-4 py-3 text-slate-500 tabular-nums">{new Date(tx.timestamp).toLocaleString()}</td>
                    <td className="px-4 py-3">
                      <RiskBadge level={tx.risk_level} score={tx.fraud_risk_score} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusPill status={tx.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => setSelected(tx)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-200 text-slate-700 hover:border-[#084AF3] hover:text-[#084AF3]"
                      >
                        <Eye className="w-3.5 h-3.5" /> View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination
          page={page}
          totalCount={count}
          onPageChange={(p) => {
            setPage(p);
            loadTransactions(p);
          }}
        />
      </div>

      {/* Transaction Risk Detail Modal */}
      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Transaction Intelligence — ${selected?.transaction_id || ''}`} maxWidth="max-w-3xl">
        {selected && (
          <div className="space-y-5 text-xs">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3.5 bg-slate-50 rounded-lg border border-slate-200">
              <div>
                <div className="text-slate-500">Amount</div>
                <div className="text-sm font-mono font-bold text-slate-900 mt-0.5">{formatINR(selected.amount, selected.currency)}</div>
              </div>
              <div>
                <div className="text-slate-500">Customer Baseline Avg</div>
                <div className="text-sm font-mono font-semibold text-slate-800 mt-0.5">{formatINR(selected.customer_historical_avg, selected.currency)}</div>
              </div>
              <div>
                <div className="text-slate-500">Overall Risk</div>
                <div className="mt-0.5"><RiskBadge level={selected.risk_level} score={selected.fraud_risk_score} /></div>
              </div>
              <div>
                <div className="text-slate-500">Classification</div>
                <div className="mt-0.5"><StatusPill status={selected.fraud_classification} /></div>
              </div>
            </div>

            {selected.risk_assessment && (
              <>
                <div className="p-4 rounded-lg border border-slate-200 bg-white">
                  <div className="font-semibold text-slate-800 mb-1.5">Explainable Risk Assessment ({selected.risk_assessment.aggregation_method})</div>
                  <p className="text-slate-600 leading-relaxed">{selected.risk_assessment.explanation_text}</p>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-3 border-t border-slate-100">
                    <div>
                      <span className="text-slate-500">Rule Engine</span>
                      <div className="font-mono font-semibold text-slate-900">{selected.risk_assessment.rule_score.toFixed(1)} / 100</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Isolation Forest</span>
                      <div className="font-mono font-semibold text-slate-900">{selected.risk_assessment.isolation_forest_score.toFixed(1)} / 100</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Random Forest</span>
                      <div className="font-mono font-semibold text-slate-900">
                        {selected.risk_assessment.random_forest_prob !== null ? `${(selected.risk_assessment.random_forest_prob * 100).toFixed(1)}%` : 'Untrained'}
                      </div>
                    </div>
                    <div>
                      <span className="text-slate-500">XGBoost</span>
                      <div className="font-mono font-semibold text-slate-900">
                        {selected.risk_assessment.xgboost_prob !== null ? `${(selected.risk_assessment.xgboost_prob * 100).toFixed(1)}%` : 'Untrained'}
                      </div>
                    </div>
                  </div>
                </div>

                {selected.risk_assessment.triggered_rules?.length > 0 && (
                  <div>
                    <div className="font-semibold text-slate-800 mb-2">Triggered Detection Rules</div>
                    <div className="space-y-1.5">
                      {selected.risk_assessment.triggered_rules.map((r, i) => (
                        <div key={i} className="p-2.5 rounded border border-amber-200 bg-amber-50/50 flex items-center justify-between gap-2">
                          <div>
                            <div className="font-semibold text-slate-900">{r.name}</div>
                            <div className="text-slate-600">{r.reason}</div>
                          </div>
                          <StatusPill status={r.severity} />
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {selected.risk_assessment.shap_contributions?.length > 0 && (
                  <div>
                    <div className="font-semibold text-slate-800 mb-2">Top SHAP Feature Attributions</div>
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                      {selected.risk_assessment.shap_contributions.map((s) => (
                        <div key={s.feature} className="p-2 rounded border border-slate-200 bg-slate-50 flex items-center justify-between">
                          <span className="font-mono text-[11px] text-slate-700">{s.feature}</span>
                          <span className={`font-mono font-semibold ${s.shap_impact >= 0 ? 'text-red-600' : 'text-emerald-700'}`}>
                            {s.shap_impact >= 0 ? `+${s.shap_impact.toFixed(3)}` : s.shap_impact.toFixed(3)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}

            <div className="flex justify-end gap-2 pt-2 border-t border-slate-200">
              {hasPermission('transactions.import') && (
                <button
                  onClick={() => handleRescore(selected.id)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-slate-300 text-slate-700 hover:bg-slate-50"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> Re-score Transaction
                </button>
              )}
              <button onClick={() => setSelected(null)} className="px-4 py-1.5 rounded bg-[#012371] text-white">
                Close
              </button>
            </div>
          </div>
        )}
      </Modal>

      {/* Simulate / Record Live Transaction Modal */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Record & Score Live Transaction">
        <form onSubmit={handleCreateLiveTx} className="space-y-3 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Transaction ID</label>
              <input required value={newTx.transaction_id} onChange={(e) => setNewTx({ ...newTx, transaction_id: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Customer ID</label>
              <input required value={newTx.customer_id} onChange={(e) => setNewTx({ ...newTx, customer_id: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Amount (INR)</label>
              <input type="number" step="0.01" required value={newTx.amount} onChange={(e) => setNewTx({ ...newTx, amount: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Origin Location</label>
              <input required value={newTx.origin_location} onChange={(e) => setNewTx({ ...newTx, origin_location: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Transaction Type</label>
              <select value={newTx.transaction_type} onChange={(e) => setNewTx({ ...newTx, transaction_type: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                <option value="CARD_PAYMENT">CARD PAYMENT</option>
                <option value="UPI">UPI</option>
                <option value="ONLINE_TRANSFER">ONLINE TRANSFER</option>
                <option value="INTERNATIONAL_TRANSFER">INTERNATIONAL TRANSFER</option>
                <option value="CRYPTO_PURCHASE">CRYPTO PURCHASE</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Payment Method</label>
              <select value={newTx.payment_method} onChange={(e) => setNewTx({ ...newTx, payment_method: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                <option value="UPI">UPI</option>
                <option value="CREDIT_CARD">CREDIT CARD</option>
                <option value="NET_BANKING">NET BANKING</option>
                <option value="WIRE">WIRE</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Merchant Category</label>
              <select value={newTx.merchant_category} onChange={(e) => setNewTx({ ...newTx, merchant_category: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                <option value="GROCERIES">GROCERIES</option>
                <option value="RETAIL">RETAIL</option>
                <option value="ELECTRONICS">ELECTRONICS</option>
                <option value="CRYPTO_EXCHANGE">CRYPTO EXCHANGE</option>
                <option value="WIRE_SERVICES">WIRE SERVICES</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Device ID</label>
              <input value={newTx.device_id} onChange={(e) => setNewTx({ ...newTx, device_id: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-slate-200">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-3 py-1.5 border border-slate-300 rounded text-slate-700">Cancel</button>
            <button type="submit" disabled={submitting} className="px-4 py-1.5 bg-[#084AF3] text-white rounded font-medium">
              {submitting ? 'Scoring...' : 'Submit & Score'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

// Responsive overflow-x-auto ledger table and inline error alert handling
