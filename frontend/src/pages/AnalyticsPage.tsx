import { useCallback, useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../lib/api';
import { CHART_PALETTE } from '../lib/format';
import type { AnalyticsResponse } from '../types/api';
import { DataNoticeBanner } from '../components/DataNoticeBanner';
import { EmptyState, LoadingPanel } from '../components/EmptyState';
import { PageHeader } from '../components/PageHeader';

function pickKey(rows: Array<Record<string, unknown>> | undefined, candidates: string[]): string {
  if (!rows || !rows.length) return candidates[0];
  const keys = Object.keys(rows[0]);
  return candidates.find((c) => keys.includes(c)) || keys[0];
}

export function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.analytics();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load analytics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const tooltipStyle = {
    backgroundColor: '#FFFFFF',
    border: '1px solid #DDDCD3',
    borderRadius: '10px',
    fontSize: '12.5px',
    fontFamily: 'Inter',
  };

  const eventNameKey = pickKey(data?.event_distribution, ['notification_type', 'name', 'category', 'event_type']);
  const eventValKey = pickKey(data?.event_distribution, ['total_count', 'count', 'value']);

  const monthlyKey = pickKey(data?.monthly_events, ['month', 'period', 'date']);
  const monthlyValKey = pickKey(data?.monthly_events, ['total_count', 'count', 'events']);

  const histBinKey = pickKey(data?.risk_histogram, ['bin', 'range', 'bucket', 'label']);
  const histValKey = pickKey(data?.risk_histogram, ['count', 'value']);

  const fiNameKey = pickKey(data?.feature_importance, ['feature', 'name', 'column']);
  const fiValKey = pickKey(data?.feature_importance, ['importance', 'score', 'value']);

  const loadingBandKey = pickKey(data?.loading_band_distribution, ['band', 'loading_band', 'category', 'name']);
  const loadingValKey = pickKey(data?.loading_band_distribution, ['count', 'value', 'rows']);

  const partsNameKey = pickKey(data?.top_parts_serviced, ['part', 'parts_serviced', 'name', 'category']);
  const partsValKey = pickKey(data?.top_parts_serviced, ['count', 'value']);

  return (
    <div className="space-y-6">
      <PageHeader
        index="04"
        eyebrow="Exploratory & Model Analytics"
        title="Signal & Curves"
        description="Solid-fill Recharts visualisations derived directly from verified dataset summaries, feature importances, and validation evaluation curves."
        accent="#A78BFA"
        actions={
          <button
            type="button"
            onClick={load}
            className="inline-flex items-center gap-2 rounded-[10px] border border-[#DDDCD3] bg-white px-4 py-2 text-[13px] font-medium text-[#202522] hover:bg-[#EFECE3] cursor-pointer"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        }
      />

      {loading && <LoadingPanel label="Loading analytics datasets…" />}

      {!loading && error && (
        <EmptyState
          title="Analytics endpoint unavailable"
          description={error}
          variant="error"
          onRetry={load}
        />
      )}

      {!loading && !error && data && (
        <>
          {data.notes && data.notes.length > 0 && (
            <DataNoticeBanner status="limited" warnings={data.notes} compact />
          )}

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Event Distribution Bar */}
            <div className="lg:col-span-7 gw-card-lg p-6">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                04.A • Event Frequency
              </span>
              <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                Maintenance Event Distribution
              </h2>
              {data.event_distribution && data.event_distribution.length > 0 ? (
                <div className="h-[300px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.event_distribution} margin={{ bottom: 24 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" vertical={false} />
                      <XAxis
                        dataKey={eventNameKey}
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <YAxis
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Bar dataKey={eventValKey} radius={[6, 6, 0, 0]} maxBarSize={52}>
                        {data.event_distribution.map((_, idx) => (
                          <Cell key={idx} fill={CHART_PALETTE[idx % CHART_PALETTE.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <ChartEmpty label="No event distribution records returned." />
              )}
            </div>

            {/* Event Composition Pie */}
            <div className="lg:col-span-5 gw-card-lg p-6">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                04.B • Share of Events
              </span>
              <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                Category Proportion
              </h2>
              {data.event_distribution && data.event_distribution.length > 0 ? (
                <div className="h-[300px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={data.event_distribution}
                        dataKey={eventValKey}
                        nameKey={eventNameKey}
                        cx="50%"
                        cy="50%"
                        innerRadius={56}
                        outerRadius={98}
                        paddingAngle={2}
                        stroke="#FFFFFF"
                        strokeWidth={2}
                      >
                        {data.event_distribution.map((_, idx) => (
                          <Cell key={idx} fill={CHART_PALETTE[idx % CHART_PALETTE.length]} />
                        ))}
                      </Pie>
                      <Tooltip contentStyle={tooltipStyle} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <ChartEmpty label="No category proportion data available." />
              )}
            </div>

            {/* Monthly Events */}
            {data.monthly_events && data.monthly_events.length > 0 && (
              <div className="lg:col-span-12 gw-card-lg p-6">
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  04.C • Temporal Trend
                </span>
                <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                  Monthly Maintenance Events
                </h2>
                <div className="h-[260px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data.monthly_events}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" vertical={false} />
                      <XAxis
                        dataKey={monthlyKey}
                        tick={{ fill: '#73766F', fontSize: 10.5, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <YAxis
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Area
                        type="monotone"
                        dataKey={monthlyValKey}
                        stroke="#315FEA"
                        strokeWidth={2.5}
                        fill="#315FEA"
                        fillOpacity={0.14}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* Loading Band & Top Parts Serviced */}
            {data.loading_band_distribution && data.loading_band_distribution.length > 0 && (
              <div className="lg:col-span-6 gw-card-lg p-6">
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  04.D • Peak Loading Profile
                </span>
                <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                  Loading Band Distribution
                </h2>
                <div className="h-[260px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.loading_band_distribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" vertical={false} />
                      <XAxis
                        dataKey={loadingBandKey}
                        tick={{ fill: '#73766F', fontSize: 10.5, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <YAxis
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Bar dataKey={loadingValKey} fill="#27966B" radius={[5, 5, 0, 0]} maxBarSize={46} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {data.top_parts_serviced && data.top_parts_serviced.length > 0 && (
              <div className="lg:col-span-6 gw-card-lg p-6">
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  04.E • Maintenance Actions
                </span>
                <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                  Top Parts Serviced
                </h2>
                <div className="h-[260px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.top_parts_serviced.slice(0, 10)}
                      layout="vertical"
                      margin={{ left: 10, right: 20 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" horizontal={false} />
                      <XAxis
                        type="number"
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <YAxis
                        type="category"
                        dataKey={partsNameKey}
                        width={145}
                        tick={{ fill: '#202522', fontSize: 10.5, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Bar dataKey={partsValKey} fill="#A78BFA" radius={[0, 5, 5, 0]} maxBarSize={18} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* Risk Score Histogram */}
            <div className="lg:col-span-6 gw-card-lg p-6">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                04.F • Score Distribution
              </span>
              <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                Risk Score Histogram
              </h2>
              {data.risk_histogram && data.risk_histogram.length > 0 ? (
                <div className="h-[280px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={data.risk_histogram}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" vertical={false} />
                      <XAxis
                        dataKey={histBinKey}
                        tick={{ fill: '#73766F', fontSize: 10.5, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <YAxis
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Bar dataKey={histValKey} fill="#F07836" radius={[5, 5, 0, 0]} maxBarSize={40} />
                      <Line
                        type="monotone"
                        dataKey={histValKey}
                        stroke="#202522"
                        strokeWidth={2}
                        dot={{ r: 3, fill: '#202522' }}
                      />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <ChartEmpty label="Risk score histogram unavailable until valid model scores exist." />
              )}
            </div>

            {/* Feature Importance */}
            <div className="lg:col-span-6 gw-card-lg p-6">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                04.G • Model Drivers
              </span>
              <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                Global Feature Importance
              </h2>
              {data.feature_importance && data.feature_importance.length > 0 ? (
                <div className="h-[280px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.feature_importance.slice(0, 12)}
                      layout="vertical"
                      margin={{ left: 10, right: 20 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" horizontal={false} />
                      <XAxis
                        type="number"
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <YAxis
                        type="category"
                        dataKey={fiNameKey}
                        width={155}
                        tick={{ fill: '#202522', fontSize: 10.5, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Bar dataKey={fiValKey} fill="#315FEA" radius={[0, 5, 5, 0]} maxBarSize={18} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <ChartEmpty label="Feature importance is unavailable without a trained model." />
              )}
            </div>

            {/* PR Curve */}
            <div className="lg:col-span-6 gw-card-lg p-6">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                04.H • Validation Curve
              </span>
              <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                Precision–Recall Curve
              </h2>
              {data.pr_curve && data.pr_curve.length > 0 ? (
                <div className="h-[280px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data.pr_curve}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" />
                      <XAxis
                        dataKey="recall"
                        type="number"
                        domain={[0, 1]}
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                      />
                      <YAxis
                        domain={[0, 1]}
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Area
                        type="monotone"
                        dataKey="precision"
                        stroke="#27966B"
                        strokeWidth={2.5}
                        fill="#27966B"
                        fillOpacity={0.18}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <ChartEmpty label="Validation PR curve unavailable." />
              )}
            </div>

            {/* ROC Curve */}
            <div className="lg:col-span-6 gw-card-lg p-6">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                04.I • Validation Curve
              </span>
              <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">ROC Curve</h2>
              {data.roc_curve && data.roc_curve.length > 0 ? (
                <div className="h-[280px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data.roc_curve}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E6DD" />
                      <XAxis
                        dataKey="fpr"
                        type="number"
                        domain={[0, 1]}
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                      />
                      <YAxis
                        domain={[0, 1]}
                        tick={{ fill: '#73766F', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Area
                        type="monotone"
                        dataKey="tpr"
                        stroke="#315FEA"
                        strokeWidth={2.5}
                        fill="#315FEA"
                        fillOpacity={0.16}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <ChartEmpty label="Validation ROC curve unavailable." />
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

function ChartEmpty({ label }: { label: string }) {
  return (
    <div className="h-[240px] flex items-center justify-center rounded-[12px] border border-dashed border-[#DDDCD3] bg-[#F7F5EF]/50 px-6 text-center">
      <p className="font-mono text-[12px] text-[#73766F]">{label}</p>
    </div>
  );
}
