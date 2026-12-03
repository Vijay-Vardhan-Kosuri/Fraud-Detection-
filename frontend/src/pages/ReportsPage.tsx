import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import { LoadingState, PageHeader } from '../components/UI';

export const ReportsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canExport = hasPermission('reports.export');

  const [reportType, setReportType] = useState('suspicious_transactions');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState('');

  const loadReport = async (type = reportType) => {
    setLoading(true);
    setError('');
    try {
      const params: Record<string, string> = { report_type: type };
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      const res = await api.get('/analytics/reports/summary/', { params });
      setData(res.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReport(reportType);
  }, [reportType]);

  const handleExport = async (format: 'csv' | 'excel' | 'pdf') => {
    setExporting(true);
    setError('');
    try {
      const res = await api.post(
        '/analytics/reports/export/',
        { report_type: reportType, format, date_from: dateFrom || null, date_to: dateTo || null },
        { responseType: 'blob' }
      );
      const ext = format === 'excel' ? 'xlsx' : format;
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `fraudguard_${reportType}.${ext}`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(getErrorMessage(err, 'Export failed.'));
    } finally {
      setExporting(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Executive Analytics & Export Center"
        description="Generate, preview, and export regulatory, operational, model, and audit reports in CSV, Excel, or PDF formats."
        actions={
          canExport && (
            <>
              <button disabled={exporting} onClick={() => handleExport('csv')} className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-slate-300 text-slate-700 text-xs font-medium rounded-md hover:bg-slate-50">
                <Download className="w-3.5 h-3.5" /> Export CSV
              </button>
              <button disabled={exporting} onClick={() => handleExport('excel')} className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-slate-300 text-emerald-700 text-xs font-medium rounded-md hover:bg-emerald-50">
                <FileSpreadsheet className="w-3.5 h-3.5" /> Export Excel
              </button>
              <button disabled={exporting} onClick={() => handleExport('pdf')} className="inline-flex items-center gap-1.5 px-3 py-2 bg-[#084AF3] text-white text-xs font-medium rounded-md hover:bg-[#0F3BAC]">
                <FileText className="w-3.5 h-3.5" /> Export PDF
              </button>
            </>
          )
        }
      />

      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}

      <div className="bg-white border border-slate-200 rounded-lg p-4 mb-5 shadow-card grid grid-cols-1 sm:grid-cols-4 gap-3 items-end text-xs">
        <div className="sm:col-span-2">
          <label className="block font-medium text-slate-700 mb-1">Report Type</label>
          <select value={reportType} onChange={(e) => setReportType(e.target.value)} className="w-full px-3 py-1.5 border border-slate-300 rounded-md">
            {(data?.catalog || [
              { id: 'daily_transactions', name: 'Daily Transaction Report' },
              { id: 'monthly_transactions', name: 'Monthly Transaction Report' },
              { id: 'suspicious_transactions', name: 'Suspicious Transaction Report' },
              { id: 'confirmed_fraud', name: 'Confirmed Fraud Report' },
              { id: 'investigations', name: 'Investigation Case Report' },
              { id: 'customer_risk', name: 'Customer Risk Profile Report' },
              { id: 'institution_performance', name: 'Institution Performance Report' },
              { id: 'model_performance', name: 'Model Performance Report' },
              { id: 'compliance_activity', name: 'Compliance & AML Activity Report' },
              { id: 'audit_activity', name: 'Audit Activity Report' },
            ]).map((r: any) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block font-medium text-slate-700 mb-1">From Date</label>
          <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="w-full px-3 py-1.5 border border-slate-300 rounded-md" />
        </div>
        <div className="flex gap-2">
          <div className="flex-1">
            <label className="block font-medium text-slate-700 mb-1">To Date</label>
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="w-full px-3 py-1.5 border border-slate-300 rounded-md" />
          </div>
          <button onClick={() => loadReport(reportType)} className="self-end px-3 py-1.5 bg-[#012371] text-white rounded-md font-medium">
            Refresh
          </button>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
          <span className="text-sm font-semibold text-[#14161D]">{data?.title || 'Report Preview'}</span>
          <span className="text-xs text-slate-500 tabular-nums">{data?.total_rows ?? 0} total records</span>
        </div>
        {loading ? (
          <LoadingState />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                  {(data?.headers || []).map((h: string) => (
                    <th key={h} className="px-4 py-2.5 font-semibold">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.rows || []).map((row: any[], idx: number) => (
                  <tr key={idx} className="hover:bg-slate-50/70">
                    {row.map((cell, ci) => (
                      <td key={ci} className="px-4 py-2.5 text-slate-700 whitespace-nowrap">{String(cell)}</td>
                    ))}
                  </tr>
                ))}
                {(data?.rows || []).length === 0 && (
                  <tr>
                    <td colSpan={(data?.headers || []).length || 1} className="py-8 text-center text-slate-500">
                      No records matched the selected report criteria.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

// Generates live report previews and triggers authenticated blob downloads for CSV/XLSX/PDF
