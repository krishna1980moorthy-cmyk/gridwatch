import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  Brain,
  CheckCircle2,
  Database,
  RefreshCw,
  ShieldAlert,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../lib/api';
import { formatNumber, formatScore, getRiskColor } from '../lib/format';
import type { OverviewResponse, TransformerRankingItem } from '../types/api';
import { DataNoticeBanner } from '../components/DataNoticeBanner';
import { EmptyState, LoadingPanel } from '../components/EmptyState';
import { PageHeader } from '../components/PageHeader';
import { RiskBadge, RiskBar } from '../components/RiskBadge';

export function OverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [topItems, setTopItems] = useState<TransformerRankingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, rk] = await Promise.all([
        api.overview(),
        api.rankings({ page: 1, page_size: 8, sort_by: 'rank', sort_dir: 'asc' }).catch(() => null),
      ]);
      setData(ov);
      setTopItems(rk?.items ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load executive overview.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const counts = data?.counts ?? {};
  const rs = data?.risk_summary ?? {};
  const ms = data?.model_summary ?? {};
  const isBlocked = data?.data_integrity_status === 'blocked';

  const riskPie = [
    { category: 'High', count: rs.high_risk_count ?? counts.high_risk_count ?? 0 },
    { category: 'Medium', count: rs.medium_risk_count ?? counts.medium_risk_count ?? 0 },
    { category: 'Low', count: rs.low_risk_count ?? counts.low_risk_count ?? 0 },
  ].filter((d) => d.count > 0);

  return (
    <div className="space-y-6 lg:space-y-8">
      <PageHeader
        index="01"
        eyebrow="Executive Overview • Odisha Distribution Network"
        title="Grid Risk Intelligence."
        description="Live operational snapshot grounded strictly in verified dataset artifacts, model validation outputs, and honest data-integrity checks."
        accent="#315FEA"
        hero
        actions={
          <>
            <button
              type="button"
              onClick={load}
              className="inline-flex items-center gap-2 rounded-[10px] border border-[#DDDCD3] bg-white px-4 py-2.5 text-[13px] font-medium text-[#202522] hover:bg-[#EFECE3] transition-colors cursor-pointer"
            >
              <RefreshCw className="h-4 w-4" />
              Refresh
            </button>
            <Link
              to="/predictions"
              className="inline-flex items-center gap-2 rounded-[10px] px-4 py-2.5 text-[13px] font-medium text-white hover:opacity-90 transition-opacity"
              style={{ backgroundColor: '#315FEA' }}
            >
              <Brain className="h-4 w-4" />
              AI Predictions
            </Link>
          </>
        }
      />

      {loading && <LoadingPanel label="Fetching live overview from FastAPI…" />}

      {!loading && error && (
        <EmptyState
          title="Backend overview unavailable"
          description={error}
          variant="error"
          onRetry={load}
        />
      )}

      {!loading && !error && data && (
        <>
          <DataNoticeBanner
            status={data.data_integrity_status}
            isBlocked={isBlocked}
            warnings={data.data_integrity_warnings}
          />

          {/* Asymmetric Editorial Stat Grid */}
          <section className="grid grid-cols-1 md:grid-cols-12 gap-4 lg:gap-5">
            <div
              className="md:col-span-5 rounded-[16px] p-6 lg:p-7 text-white flex flex-col justify-between min-h-[200px]"
              style={{ backgroundColor: '#315FEA' }}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-[0.09em] text-white/80">
                  Prediction Candidates
                </span>
                <Database className="h-5 w-5 text-white/80" />
              </div>
              <div className="mt-6">
                <div className="gw-stat-giant">
                  {formatNumber(counts.prediction_candidates ?? rs.candidate_count)}
                </div>
                <p className="mt-2 text-[13.5px] text-white/85">
                  DT Master rows: {formatNumber(counts.dt_master_rows)} • Peak loading rows:{' '}
                  {formatNumber(counts.dt_peak_loading_rows)}.
                </p>
              </div>
            </div>

            <div className="md:col-span-4 grid grid-cols-1 gap-4 lg:gap-5">
              <div className="gw-card p-5 lg:p-6 flex items-center justify-between">
                <div>
                  <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                    High Risk Candidates
                  </span>
                  <div className="mt-2 gw-stat-giant text-[#202522]">
                    {formatNumber(rs.high_risk_count ?? counts.high_risk_count)}
                  </div>
                  <div className="mt-1.5 font-mono text-[11px] text-[#73766F]">
                    {rs.scoring_available
                      ? `Source: ${rs.scoring_source || 'pipeline'}`
                      : 'Scoring unavailable'}
                  </div>
                </div>
                <div
                  className="h-12 w-12 rounded-[12px] flex items-center justify-center text-white shrink-0"
                  style={{ backgroundColor: '#F07836' }}
                >
                  <ShieldAlert className="h-6 w-6" />
                </div>
              </div>

              <div className="gw-card p-5 lg:p-6 flex items-center justify-between">
                <div>
                  <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                    Total Maintenance Rows
                  </span>
                  <div className="mt-2 gw-stat-giant text-[#202522]">
                    {formatNumber(counts.total_maintenance_rows)}
                  </div>
                  <div className="mt-1.5 font-mono text-[11px] text-[#73766F]">
                    Failure events: {formatNumber(counts.total_failure_events)}
                  </div>
                </div>
                <div
                  className="h-12 w-12 rounded-[12px] flex items-center justify-center text-white shrink-0"
                  style={{ backgroundColor: '#27966B' }}
                >
                  <CheckCircle2 className="h-6 w-6" />
                </div>
              </div>
            </div>

            <div className="md:col-span-3 gw-card p-5 lg:p-6 flex flex-col justify-between bg-[#FFFFFF]">
              <div>
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                    Model Health
                  </span>
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{
                      backgroundColor: ms.model_available ? '#27966B' : isBlocked ? '#D94B49' : '#F2D36B',
                    }}
                  />
                </div>
                <div
                  className="mt-3 text-[20px] font-semibold text-[#202522] leading-tight"
                  style={{ fontFamily: 'var(--font-display)' }}
                >
                  {ms.selected_model || (ms.model_available ? 'Loaded' : 'Not Available')}
                </div>
                <div className="mt-4 space-y-2.5 border-t border-[#DDDCD3] pt-3.5 text-[13px]">
                  <div className="flex justify-between">
                    <span className="text-[#73766F]">Validation AP</span>
                    <span className="font-mono font-semibold text-[#202522]">
                      {formatScore(ms.validation_average_precision, 4)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#73766F]">ROC-AUC</span>
                    <span className="font-mono font-semibold text-[#202522]">
                      {formatScore(ms.validation_roc_auc, 4)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#73766F]">Test Labels</span>
                    <span className="font-mono font-semibold text-[#202522]">
                      {ms.hidden_test_labels_available ? 'Yes' : 'Withheld'}
                    </span>
                  </div>
                </div>
              </div>
              <Link
                to="/model"
                className="mt-4 inline-flex items-center justify-between rounded-[8px] border border-[#DDDCD3] bg-[#F7F5EF] px-3 py-2 font-mono text-[11px] font-medium uppercase tracking-[0.05em] text-[#202522] hover:bg-[#EFECE3]"
              >
                Model Report
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </section>

          {/* Wide Chart + Split Risk Overview */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-8 gw-card-lg p-6">
              <div className="flex flex-wrap items-baseline justify-between gap-2 mb-5">
                <div>
                  <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                    01.A • Train vs Validation Split
                  </span>
                  <h2 className="mt-1 text-[22px] font-semibold text-[#202522]">
                    Maintenance Notification Breakdown
                  </h2>
                </div>
                <span className="font-mono text-[11px] text-[#73766F] px-2.5 py-1 rounded-[6px] bg-[#F7F5EF] border border-[#DDDCD3]">
                  Unique IDs: {formatNumber(counts.unique_maintenance_ids)}
                </span>
              </div>

              {data.maintenance_breakdown && data.maintenance_breakdown.length > 0 ? (
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.maintenance_breakdown}
                      margin={{ top: 8, right: 16, left: 0, bottom: 24 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" vertical={false} />
                      <XAxis
                        dataKey="notification_type"
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <YAxis
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#FFFFFF',
                          border: '1px solid #DDDCD3',
                          borderRadius: '10px',
                          fontSize: '13px',
                        }}
                      />
                      <Bar dataKey="train_count" name="Train" fill="#315FEA" radius={[5, 5, 0, 0]} maxBarSize={42} />
                      <Bar dataKey="val_count" name="Validation" fill="#F07836" radius={[5, 5, 0, 0]} maxBarSize={42} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-[240px] flex items-center justify-center rounded-[12px] border border-dashed border-[#DDDCD3] bg-[#F7F5EF]/50 text-[13.5px] text-[#73766F]">
                  No maintenance breakdown returned by backend.
                </div>
              )}
            </div>

            <div className="lg:col-span-4 gw-card-lg p-6 flex flex-col">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                01.B • Risk Breakdown
              </span>
              <h2 className="mt-1 text-[22px] font-semibold text-[#202522]">Tier Overview</h2>

              {riskPie.length > 0 ? (
                <>
                  <div className="h-[210px] w-full mt-2">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={riskPie}
                          dataKey="count"
                          nameKey="category"
                          cx="50%"
                          cy="50%"
                          innerRadius={52}
                          outerRadius={82}
                          paddingAngle={2}
                          stroke="#FFFFFF"
                          strokeWidth={2}
                        >
                          {riskPie.map((entry, idx) => (
                            <Cell key={idx} fill={getRiskColor(entry.category)} />
                          ))}
                        </Pie>
                        <Tooltip
                          contentStyle={{
                            backgroundColor: '#FFFFFF',
                            border: '1px solid #DDDCD3',
                            borderRadius: '10px',
                            fontSize: '13px',
                          }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="mt-auto space-y-2 border-t border-[#DDDCD3] pt-3">
                    {riskPie.map((row) => (
                      <div key={row.category} className="flex items-center justify-between text-[13px]">
                        <div className="flex items-center gap-2">
                          <span
                            className="h-2.5 w-2.5 rounded-full"
                            style={{ backgroundColor: getRiskColor(row.category) }}
                          />
                          <span className="font-medium text-[#202522]">{row.category}</span>
                        </div>
                        <span className="font-mono text-[12px] text-[#73766F]">
                          {formatNumber(row.count)}
                        </span>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                <div className="flex-1 flex items-center justify-center rounded-[12px] border border-dashed border-[#DDDCD3] bg-[#F7F5EF]/50 mt-4 p-6 text-center text-[13.5px] text-[#73766F]">
                  No scored risk tiers available yet.
                </div>
              )}
            </div>
          </section>

          {/* Bottom Split */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-8 gw-card-lg overflow-hidden">
              <div className="flex items-center justify-between px-6 py-5 border-b border-[#DDDCD3]">
                <div>
                  <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                    01.C • Priority Watchlist
                  </span>
                  <h2 className="mt-0.5 text-[20px] font-semibold text-[#202522]">
                    Top Ranked Transformers
                  </h2>
                </div>
                <Link
                  to="/ranking"
                  className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium uppercase tracking-[0.06em] text-[#315FEA] hover:underline"
                >
                  Full Ranking
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              {topItems.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                        <th className="py-3 px-5">Rank</th>
                        <th className="py-3 px-5">Transformer ID</th>
                        <th className="py-3 px-5">Risk Tier</th>
                        <th className="py-3 px-5">Score</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#DDDCD3] text-[13.5px]">
                      {topItems.map((item, idx) => (
                        <tr key={item.transformer_id} className="hover:bg-[#F7F5EF]/70">
                          <td className="py-3 px-5 font-mono text-[12px] text-[#73766F]">
                            #{item.rank ?? idx + 1}
                          </td>
                          <td className="py-3 px-5">
                            <Link
                              to={`/transformers/${encodeURIComponent(item.transformer_id)}`}
                              className="font-mono font-medium text-[#315FEA] hover:underline"
                            >
                              {item.transformer_id}
                            </Link>
                          </td>
                          <td className="py-3 px-5">
                            <RiskBadge category={item.risk_category} />
                          </td>
                          <td className="py-3 px-5">
                            <RiskBar score={item.risk_score} category={item.risk_category} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="p-8 text-center text-[13.5px] text-[#73766F]">
                  No ranked transformer predictions available.
                </div>
              )}
            </div>

            <div className="lg:col-span-4 rounded-[16px] p-6 border border-[#DDDCD3] bg-[#F2D36B] flex flex-col justify-between">
              <div>
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#202522]/75">
                  01.D • Verified Counts
                </span>
                <h2 className="mt-1 text-[22px] font-semibold text-[#202522]">
                  Evidence Footprint
                </h2>
                <div className="mt-5 space-y-3 text-[13.5px]">
                  <div className="flex justify-between items-center border-b border-[#202522]/15 pb-2">
                    <span className="text-[#202522]/80">Train maintenance rows</span>
                    <span className="font-mono font-semibold text-[#202522]">
                      {formatNumber(counts.train_maintenance_rows)}
                    </span>
                  </div>
                  <div className="flex justify-between items-center border-b border-[#202522]/15 pb-2">
                    <span className="text-[#202522]/80">Validation maintenance rows</span>
                    <span className="font-mono font-semibold text-[#202522]">
                      {formatNumber(counts.val_maintenance_rows)}
                    </span>
                  </div>
                  <div className="flex justify-between items-center border-b border-[#202522]/15 pb-2">
                    <span className="text-[#202522]/80">Null maintenance ID rows</span>
                    <span className="font-mono font-semibold text-[#202522]">
                      {formatNumber(counts.null_maintenance_id_rows)}
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-[#202522]/80">Tier Policy</span>
                    <span className="font-mono text-[12px] font-semibold text-[#202522]">
                      {data.risk_tier_policy?.policy_type === 'rank_based'
                        ? `Rank (Top ${data.risk_tier_policy.critical_max_rank}/${data.risk_tier_policy.high_max_rank}/${data.risk_tier_policy.medium_max_rank})`
                        : '—'}
                    </span>
                  </div>
                </div>
              </div>
              <Link
                to="/data"
                className="mt-6 inline-flex items-center justify-center gap-2 rounded-[10px] bg-[#202522] px-4 py-2.5 text-[13px] font-medium text-white hover:opacity-90"
              >
                Inspect Raw Files
                <ArrowUpRight className="h-4 w-4" />
              </Link>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
