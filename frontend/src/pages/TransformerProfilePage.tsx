import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ClipboardCheck,
  Search,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../lib/api';
import { formatDateTime, formatScore, getRiskColor } from '../lib/format';
import type { TransformerProfileResponse } from '../types/api';
import { EmptyState, LoadingPanel } from '../components/EmptyState';
import { PageHeader } from '../components/PageHeader';
import { RiskBadge, RiskBar } from '../components/RiskBadge';

type PriorityOption = 'Critical' | 'High' | 'Medium' | 'Low' | 'Deferred';

export function TransformerProfilePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [lookupId, setLookupId] = useState(id || '');
  const [profile, setProfile] = useState<TransformerProfileResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [priority, setPriority] = useState<PriorityOption>('High');
  const [status, setStatus] = useState('Pending Review');
  const [recommendedAction, setRecommendedAction] = useState('');
  const [inspectorName, setInspectorName] = useState('');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitMsg, setSubmitMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const loadProfile = useCallback(async (targetId: string) => {
    setLoading(true);
    setError(null);
    setSubmitMsg(null);
    try {
      const res = await api.transformer(targetId);
      setProfile(res);
    } catch (err) {
      setProfile(null);
      setError(err instanceof Error ? err.message : 'Unable to load transformer profile.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (id) {
      setLookupId(id);
      loadProfile(id);
    } else {
      setProfile(null);
      setError(null);
    }
  }, [id, loadProfile]);

  const handleLookup = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = lookupId.trim();
    if (!cleaned) return;
    navigate(`/transformers/${encodeURIComponent(cleaned)}`);
  };

  const handleInspectionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSubmitting(true);
    setSubmitMsg(null);
    try {
      await api.submitInspection(profile.transformer_id, {
        priority,
        status: status.trim() || 'Pending Review',
        recommended_action: recommendedAction.trim() || undefined,
        inspector_name: inspectorName.trim() || undefined,
        notes: notes.trim() || 'Advisory inspection queued via GRIDWATCH dashboard.',
      });
      setSubmitMsg({
        type: 'ok',
        text: 'Advisory inspection logged to SQLite audit trail.',
      });
      setNotes('');
      setRecommendedAction('');
      await loadProfile(profile.transformer_id);
    } catch (err) {
      setSubmitMsg({
        type: 'err',
        text: err instanceof Error ? err.message : 'Failed to log inspection priority.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const shapChartData = (profile?.explanation?.features ?? [])
    .slice(0, 12)
    .map((f) => ({
      feature: f.feature.length > 26 ? `${f.feature.slice(0, 24)}…` : f.feature,
      value: Number(f.contribution ?? f.shap_value ?? f.impact ?? f.importance ?? 0),
    }));

  return (
    <div className="space-y-6">
      <PageHeader
        index="03"
        eyebrow="Individual Transformer Profile"
        title={id ? id : 'Asset Lookup'}
        description="Inspect verified attributes, linked maintenance history, SHAP feature explanations, missing-data warnings, and advisory inspection workflows."
        accent="#27966B"
        actions={
          <Link
            to="/ranking"
            className="inline-flex items-center gap-2 rounded-[10px] border border-[#DDDCD3] bg-white px-4 py-2 text-[13px] font-medium text-[#202522] hover:bg-[#EFECE3]"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Ranking
          </Link>
        }
      />

      <form onSubmit={handleLookup} className="gw-card p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-[#73766F] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={lookupId}
            onChange={(e) => setLookupId(e.target.value)}
            placeholder="Enter exact Transformer ID (from 02 Transformer Ranking)…"
            className="w-full rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] pl-10 pr-4 py-2.5 font-mono text-[13.5px] text-[#202522] focus:outline-none focus:border-[#27966B]"
          />
        </div>
        <button
          type="submit"
          className="rounded-[10px] px-5 py-2.5 text-[13.5px] font-medium text-white cursor-pointer hover:opacity-90"
          style={{ backgroundColor: '#27966B' }}
        >
          Load Profile
        </button>
      </form>

      {!id && (
        <EmptyState
          title="Select a transformer to inspect"
          description="Enter a transformer ID above or click any row in the 02 Transformer Ranking table to view its attributes, risk score, feature contributions, and inspection log."
          action={
            <Link
              to="/ranking"
              className="rounded-[10px] px-4 py-2 text-[13px] font-medium text-white"
              style={{ backgroundColor: '#315FEA' }}
            >
              Browse Ranking
            </Link>
          }
        />
      )}

      {id && loading && <LoadingPanel label={`Loading profile for ${id}…`} />}

      {id && !loading && error && (
        <EmptyState
          title="Profile could not be loaded"
          description={error}
          variant="error"
          onRetry={() => loadProfile(id)}
        />
      )}

      {id && !loading && !error && profile && (
        <>
          {profile.missing_data_warnings && profile.missing_data_warnings.length > 0 && (
            <div
              className="rounded-[12px] border border-[#DDDCD3] bg-white p-4"
              style={{ borderLeftWidth: '5px', borderLeftColor: '#F07836' }}
            >
              <div className="flex items-start gap-3">
                <AlertTriangle className="h-5 w-5 text-[#F07836] shrink-0 mt-0.5" />
                <div>
                  <div className="font-mono text-[11px] font-semibold uppercase tracking-[0.06em] text-[#202522]">
                    Missing Data & Integrity Warnings
                  </div>
                  <ul className="mt-1 space-y-1 text-[13px] text-[#555852]">
                    {profile.missing_data_warnings.map((w, i) => (
                      <li key={i}>• {w}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}

          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div
              className="lg:col-span-5 rounded-[16px] p-6 lg:p-7 text-white flex flex-col justify-between"
              style={{ backgroundColor: getRiskColor(profile.risk_category) }}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-[0.09em] opacity-85">
                  Risk Assessment
                </span>
                <RiskBadge category={profile.risk_category} />
              </div>
              <div className="mt-6">
                <div className="gw-stat-giant">{formatScore(profile.risk_score, 4)}</div>
                <div className="mt-2 font-mono text-[12px] opacity-90">
                  Rank: {profile.rank ? `#${profile.rank}` : 'Unranked'} • ID Type:{' '}
                  {profile.id_type || '—'}
                </div>
                <div className="mt-2 flex flex-wrap gap-2 font-mono text-[10.5px] uppercase">
                  <span className="rounded bg-white/20 px-2 py-0.5">
                    Candidates: {profile.found_in_candidates ? 'Yes' : 'No'}
                  </span>
                  <span className="rounded bg-white/20 px-2 py-0.5">
                    Maintenance: {profile.found_in_maintenance ? 'Yes' : 'No'}
                  </span>
                  <span className="rounded bg-white/20 px-2 py-0.5">
                    Master: {profile.found_in_master ? 'Yes' : 'No'}
                  </span>
                </div>
              </div>
            </div>

            <div className="lg:col-span-7 gw-card-lg p-6">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                Verified Attributes
              </span>
              <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-4">
                Transformer Specification
              </h2>
              {profile.attributes && Object.keys(profile.attributes).length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-2.5 text-[13.5px]">
                  {Object.entries(profile.attributes).map(([k, v]) => (
                    <div
                      key={k}
                      className="flex items-center justify-between border-b border-[#DDDCD3] py-1.5 gap-3"
                    >
                      <span className="font-mono text-[11.5px] text-[#73766F] truncate">{k}</span>
                      <span className="font-mono text-[12.5px] font-medium text-[#202522] text-right truncate">
                        {v === null || v === undefined || v === '' ? '—' : String(v)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-[13.5px] text-[#73766F]">
                  No master attributes available for this transformer ID.
                </p>
              )}
            </div>
          </section>

          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 gw-card-lg p-6">
              <div className="flex items-center justify-between mb-1">
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  Explainability
                </span>
                {profile.explanation?.source && (
                  <span className="font-mono text-[10.5px] text-[#73766F]">
                    Source: {profile.explanation.source}
                  </span>
                )}
              </div>
              <h2 className="text-[20px] font-semibold text-[#202522] mb-4">
                Feature Contributions (SHAP / Impact)
              </h2>
              {shapChartData.length > 0 ? (
                <div className="h-[320px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={shapChartData}
                      layout="vertical"
                      margin={{ top: 4, right: 20, left: 20, bottom: 4 }}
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
                        dataKey="feature"
                        width={160}
                        tick={{ fill: '#202522', fontSize: 11, fontFamily: 'IBM Plex Mono' }}
                        axisLine={{ stroke: '#DDDCD3' }}
                        tickLine={false}
                      />
                      <ReferenceLine x={0} stroke="#202522" strokeWidth={1} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#FFFFFF',
                          border: '1px solid #DDDCD3',
                          borderRadius: '10px',
                          fontSize: '12.5px',
                        }}
                      />
                      <Bar dataKey="value" radius={[4, 4, 4, 4]}>
                        {shapChartData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.value >= 0 ? '#D94B49' : '#27966B'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="rounded-[12px] border border-dashed border-[#DDDCD3] bg-[#F7F5EF]/50 p-8 text-center text-[13.5px] text-[#73766F]">
                  No SHAP or feature contribution data is available for this record.
                </div>
              )}
            </div>

            <div className="lg:col-span-5 gw-card-lg p-6">
              <div className="flex items-center gap-2 mb-1">
                <ClipboardCheck className="h-4 w-4 text-[#315FEA]" />
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  Advisory Workflow
                </span>
              </div>
              <h2 className="text-[20px] font-semibold text-[#202522]">
                Log Inspection Priority
              </h2>

              <form onSubmit={handleInspectionSubmit} className="mt-4 space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block font-mono text-[10.5px] uppercase tracking-[0.06em] text-[#73766F] mb-1">
                      Priority
                    </label>
                    <select
                      value={priority}
                      onChange={(e) => setPriority(e.target.value as PriorityOption)}
                      className="w-full rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] px-3 py-2 text-[13px] text-[#202522] focus:outline-none focus:border-[#315FEA]"
                    >
                      <option value="Critical">Critical</option>
                      <option value="High">High</option>
                      <option value="Medium">Medium</option>
                      <option value="Low">Low</option>
                      <option value="Deferred">Deferred</option>
                    </select>
                  </div>
                  <div>
                    <label className="block font-mono text-[10.5px] uppercase tracking-[0.06em] text-[#73766F] mb-1">
                      Status
                    </label>
                    <input
                      type="text"
                      value={status}
                      onChange={(e) => setStatus(e.target.value)}
                      className="w-full rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] px-3 py-2 text-[13px] text-[#202522] focus:outline-none focus:border-[#315FEA]"
                    />
                  </div>
                </div>

                <div>
                  <label className="block font-mono text-[10.5px] uppercase tracking-[0.06em] text-[#73766F] mb-1">
                    Recommended Action
                  </label>
                  <input
                    type="text"
                    value={recommendedAction}
                    onChange={(e) => setRecommendedAction(e.target.value)}
                    placeholder="e.g. Thermography & oil sampling"
                    className="w-full rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] px-3 py-2 text-[13px] text-[#202522] focus:outline-none focus:border-[#315FEA]"
                  />
                </div>

                <div>
                  <label className="block font-mono text-[10.5px] uppercase tracking-[0.06em] text-[#73766F] mb-1">
                    Inspector Name
                  </label>
                  <input
                    type="text"
                    value={inspectorName}
                    onChange={(e) => setInspectorName(e.target.value)}
                    placeholder="e.g. Grid Ops Lead"
                    className="w-full rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] px-3 py-2 text-[13px] text-[#202522] focus:outline-none focus:border-[#315FEA]"
                  />
                </div>

                <div>
                  <label className="block font-mono text-[10.5px] uppercase tracking-[0.06em] text-[#73766F] mb-1">
                    Notes
                  </label>
                  <textarea
                    rows={2}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Field observation or rationale…"
                    className="w-full rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] px-3 py-2 text-[13px] text-[#202522] focus:outline-none focus:border-[#315FEA]"
                  />
                </div>

                {submitMsg && (
                  <div
                    className="rounded-[8px] px-3 py-2 text-[12.5px] flex items-center gap-2 border"
                    style={{
                      borderColor: submitMsg.type === 'ok' ? '#27966B' : '#D94B49',
                      backgroundColor: '#F7F5EF',
                    }}
                  >
                    <CheckCircle2
                      className="h-4 w-4 shrink-0"
                      style={{ color: submitMsg.type === 'ok' ? '#27966B' : '#D94B49' }}
                    />
                    {submitMsg.text}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full rounded-[10px] px-4 py-2.5 text-[13.5px] font-medium text-white cursor-pointer disabled:opacity-60 hover:opacity-90"
                  style={{ backgroundColor: '#315FEA' }}
                >
                  {submitting ? 'Saving to audit log…' : 'Record Advisory Priority'}
                </button>
              </form>

              {profile.inspections && profile.inspections.length > 0 && (
                <div className="mt-5 border-t border-[#DDDCD3] pt-4">
                  <div className="font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F] mb-2">
                    Recent Logged Actions
                  </div>
                  <div className="space-y-2 max-h-[160px] overflow-y-auto">
                    {profile.inspections.map((ins, i) => (
                      <div
                        key={ins.id ?? i}
                        className="rounded-[8px] border border-[#DDDCD3] bg-[#F7F5EF] px-3 py-2 text-[12.5px]"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-mono font-semibold uppercase text-[#202522]">
                            {ins.priority} • {ins.status || 'Logged'}
                          </span>
                          <span className="font-mono text-[11px] text-[#73766F]">
                            {formatDateTime(ins.created_at)}
                          </span>
                        </div>
                        {ins.notes && <p className="mt-0.5 text-[#555852]">{ins.notes}</p>}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </section>

          <section className="gw-card-lg overflow-hidden">
            <div className="px-6 py-5 border-b border-[#DDDCD3] flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  Maintenance Log
                </span>
                <h2 className="mt-0.5 text-[20px] font-semibold text-[#202522]">
                  Historical Maintenance Records
                </h2>
              </div>
              <span
                className="gw-pill px-2.5 py-1 border border-[#DDDCD3]"
                style={{
                  backgroundColor: profile.found_in_maintenance ? '#27966B' : '#F2D36B',
                  color: profile.found_in_maintenance ? '#FFFFFF' : '#202522',
                }}
              >
                {profile.found_in_maintenance ? 'Matched in Logs' : 'No Maintenance Link'}
              </span>
            </div>

            {profile.risk_score !== null && profile.risk_score !== undefined && (
              <div className="px-6 py-3 bg-[#F7F5EF]/50 border-b border-[#DDDCD3] flex items-center gap-4">
                <span className="font-mono text-[11px] uppercase text-[#73766F]">Risk Meter</span>
                <div className="flex-1 max-w-[360px]">
                  <RiskBar score={profile.risk_score} category={profile.risk_category} />
                </div>
              </div>
            )}

            {profile.maintenance_history && profile.maintenance_history.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                      <th className="py-3 px-5">Date</th>
                      <th className="py-3 px-5">Split</th>
                      <th className="py-3 px-5">Type</th>
                      <th className="py-3 px-5">Notification Text</th>
                      <th className="py-3 px-5">Parts Serviced</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DDDCD3] text-[13px]">
                    {profile.maintenance_history.map((m, i) => (
                      <tr key={i} className="hover:bg-[#F7F5EF]/60">
                        <td className="py-3 px-5 font-mono text-[12px] text-[#73766F] whitespace-nowrap">
                          {m.notif_date || m.malfunct_start || '—'}
                        </td>
                        <td className="py-3 px-5 font-mono text-[11.5px] uppercase text-[#73766F]">
                          {m.split || '—'}
                        </td>
                        <td className="py-3 px-5 font-mono font-medium text-[#202522]">
                          {m.notification_type || '—'}
                        </td>
                        <td className="py-3 px-5 text-[#555852]">
                          {m.notification_text || m.equipment_text || '—'}
                        </td>
                        <td className="py-3 px-5 font-mono text-[12px] text-[#555852]">
                          {m.parts_serviced || '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-8 text-center text-[13.5px] text-[#73766F]">
                No verified maintenance events are linked to this transformer ID.
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
