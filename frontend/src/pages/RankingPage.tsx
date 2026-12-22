import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Download,
  Search,
} from 'lucide-react';
import { api } from '../lib/api';
import { formatNumber } from '../lib/format';
import type { RankingsResponse } from '../types/api';
import { DataNoticeBanner } from '../components/DataNoticeBanner';
import { EmptyState, LoadingPanel } from '../components/EmptyState';
import { PageHeader } from '../components/PageHeader';
import { RiskBadge, RiskBar } from '../components/RiskBadge';

const RISK_FILTERS = ['All', 'Critical', 'High', 'Medium', 'Low'];

export function RankingPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<RankingsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [riskCategory, setRiskCategory] = useState('All');
  const [sortBy, setSortBy] = useState('rank');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [page, setPage] = useState(1);
  const pageSize = 25;

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 250);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.rankings({
        search: debouncedSearch || undefined,
        risk_category: riskCategory,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: pageSize,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load transformer rankings.');
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, riskCategory, sortBy, sortDir, page]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((o) => (o === 'desc' ? 'asc' : 'desc'));
    } else {
      setSortBy(col);
      setSortDir(col === 'rank' || col === 'transformer_id' ? 'asc' : 'desc');
    }
    setPage(1);
  };

  const renderSortIcon = (col: string) => {
    if (sortBy !== col) return <ArrowUpDown className="h-3.5 w-3.5 opacity-50" />;
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-[#315FEA]" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-[#315FEA]" />
    );
  };

  const totalPages = data?.total_pages ?? Math.max(1, Math.ceil((data?.total ?? 0) / pageSize));
  const exportUrl = api.rankingsExportUrl({
    search: debouncedSearch || undefined,
    risk_category: riskCategory,
    sort_by: sortBy,
    sort_dir: sortDir,
  });

  return (
    <div className="space-y-6">
      <PageHeader
        index="02"
        eyebrow="Transformer Risk Ranking"
        title="Priority Queue"
        description="Search, filter, sort, and export candidate transformers ranked by verified model risk score. Click any row to open its full technical profile."
        accent="#F07836"
        actions={
          <a
            href={exportUrl}
            className="inline-flex items-center gap-2 rounded-[10px] px-4 py-2.5 text-[13px] font-medium text-white hover:opacity-90 transition-opacity"
            style={{ backgroundColor: '#202522' }}
          >
            <Download className="h-4 w-4" />
            Export CSV
          </a>
        }
      />

      {data?.integrity_note && (
        <DataNoticeBanner status="limited" note={data.integrity_note} compact />
      )}

      {/* Controls Bar */}
      <div className="gw-card p-4 flex flex-col lg:flex-row lg:items-center gap-3.5 justify-between">
        <div className="relative flex-1 max-w-[420px]">
          <Search className="h-4 w-4 text-[#73766F] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search transformer ID…"
            className="w-full rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] pl-10 pr-4 py-2 text-[13.5px] text-[#202522] placeholder:text-[#73766F] focus:outline-none focus:border-[#315FEA]"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {RISK_FILTERS.map((cat) => {
            const active = riskCategory === cat;
            return (
              <button
                key={cat}
                type="button"
                onClick={() => {
                  setRiskCategory(cat);
                  setPage(1);
                }}
                className={`rounded-[8px] px-3 py-1.5 font-mono text-[11px] font-semibold uppercase tracking-[0.05em] border cursor-pointer transition-colors ${
                  active
                    ? 'bg-[#202522] text-white border-[#202522]'
                    : 'bg-[#FFFFFF] text-[#555852] border-[#DDDCD3] hover:bg-[#F7F5EF]'
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>
      </div>

      {loading && <LoadingPanel label="Querying ranked transformers…" />}

      {!loading && error && (
        <EmptyState
          title="Unable to load rankings"
          description={error}
          variant="error"
          onRetry={load}
        />
      )}

      {!loading && !error && data && data.items.length === 0 && (
        <EmptyState
          title={data.scoring_available === false ? 'Risk ranking unavailable' : 'No matching transformers'}
          description={
            data.integrity_note ||
            'No candidate records match the current search and risk filter criteria.'
          }
          variant={data.scoring_available === false ? 'blocked' : 'empty'}
          onRetry={load}
        />
      )}

      {!loading && !error && data && data.items.length > 0 && (
        <div className="gw-card-lg overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[#DDDCD3] bg-[#F7F5EF]/60 flex items-center justify-between text-[12.5px] text-[#73766F]">
            <span className="font-mono">
              Showing {data.items.length} of {formatNumber(data.total)} records
            </span>
            <span className="font-mono">
              Page {page} / {totalPages}
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                  <th className="py-3.5 px-4">
                    <button
                      type="button"
                      onClick={() => toggleSort('rank')}
                      className="inline-flex items-center gap-1.5 cursor-pointer hover:text-[#202522]"
                    >
                      Rank {renderSortIcon('rank')}
                    </button>
                  </th>
                  <th className="py-3.5 px-4">
                    <button
                      type="button"
                      onClick={() => toggleSort('transformer_id')}
                      className="inline-flex items-center gap-1.5 cursor-pointer hover:text-[#202522]"
                    >
                      Transformer ID {renderSortIcon('transformer_id')}
                    </button>
                  </th>
                  <th className="py-3.5 px-4">Category</th>
                  <th className="py-3.5 px-4 min-w-[180px]">
                    <button
                      type="button"
                      onClick={() => toggleSort('risk_score')}
                      className="inline-flex items-center gap-1.5 cursor-pointer hover:text-[#202522]"
                    >
                      Risk Score {renderSortIcon('risk_score')}
                    </button>
                  </th>
                  <th className="py-3.5 px-4">Notifications</th>
                  <th className="py-3.5 px-4">Failures</th>
                  <th className="py-3.5 px-4">Last Event</th>
                  <th className="py-3.5 px-4">Master Join</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DDDCD3] text-[13.5px]">
                {data.items.map((item, idx) => (
                  <tr
                    key={item.transformer_id}
                    onClick={() =>
                      navigate(`/transformers/${encodeURIComponent(item.transformer_id)}`)
                    }
                    className="hover:bg-[#F7F5EF] cursor-pointer transition-colors"
                  >
                    <td className="py-3.5 px-4 font-mono text-[12px] text-[#73766F]">
                      #{item.rank ?? (page - 1) * pageSize + idx + 1}
                    </td>
                    <td className="py-3.5 px-4 font-mono font-semibold text-[#315FEA]">
                      {item.transformer_id}
                    </td>
                    <td className="py-3.5 px-4">
                      <RiskBadge category={item.risk_category} />
                    </td>
                    <td className="py-3.5 px-4">
                      <RiskBar score={item.risk_score} category={item.risk_category} />
                    </td>
                    <td className="py-3.5 px-4 font-mono text-[12.5px] text-[#202522]">
                      {formatNumber(item.notification_count)}
                    </td>
                    <td className="py-3.5 px-4 font-mono text-[12.5px] text-[#202522]">
                      {formatNumber(item.failure_count)}
                    </td>
                    <td className="py-3.5 px-4 font-mono text-[12px] text-[#73766F]">
                      {item.last_event_date || '—'}
                    </td>
                    <td className="py-3.5 px-4 font-mono text-[11px] uppercase">
                      <span
                        className="px-2 py-0.5 rounded-[5px]"
                        style={{
                          backgroundColor: item.has_master_join ? '#27966B' : '#EFECE3',
                          color: item.has_master_join ? '#FFFFFF' : '#73766F',
                        }}
                      >
                        {item.has_master_join ? 'Verified' : 'Unlinked'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="px-5 py-3.5 border-t border-[#DDDCD3] flex items-center justify-between bg-[#FFFFFF]">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1.5 rounded-[8px] border border-[#DDDCD3] px-3 py-1.5 text-[13px] font-medium text-[#202522] disabled:opacity-40 cursor-pointer hover:bg-[#F7F5EF]"
            >
              <ChevronLeft className="h-4 w-4" />
              Previous
            </button>
            <span className="font-mono text-[12px] text-[#73766F]">
              Page {page} of {totalPages}
            </span>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="inline-flex items-center gap-1.5 rounded-[8px] border border-[#DDDCD3] px-3 py-1.5 text-[13px] font-medium text-[#202522] disabled:opacity-40 cursor-pointer hover:bg-[#F7F5EF]"
            >
              Next
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
