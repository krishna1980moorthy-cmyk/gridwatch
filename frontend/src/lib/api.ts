import type {
  AnalyticsResponse,
  AuditLogItem,
  DataSummaryResponse,
  DataUploadResponse,
  HealthResponse,
  InspectionRecord,
  ModelResponse,
  OverviewResponse,
  PredictResponse,
  RankingsResponse,
  TransformerProfileResponse,
} from '../types/api';

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') || '';

export function getApiBaseDisplay(): string {
  return API_BASE || 'http://127.0.0.1:8000 (via Vite /api proxy)';
}

export class ApiError extends Error {
  status: number;
  detail?: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  let res: Response;
  try {
    res = await fetch(url, {
      ...init,
      headers: {
        Accept: 'application/json',
        ...(init?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
        ...init?.headers,
      },
    });
  } catch (err) {
    throw new ApiError(
      'Unable to reach the GRIDWATCH backend API at http://127.0.0.1:8000.',
      0,
      err,
    );
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let detail: unknown;
    try {
      const data = await res.json();
      detail = data;
      if (typeof data?.detail === 'string') {
        message = data.detail;
      } else if (typeof data?.message === 'string') {
        message = data.message;
      }
    } catch {
      const text = await res.text().catch(() => '');
      if (text) message = text.slice(0, 200);
    }
    throw new ApiError(message, res.status, detail);
  }

  return res.json() as Promise<T>;
}

export interface RankingsQuery {
  search?: string;
  risk_category?: string;
  sort_by?: string;
  sort_dir?: 'asc' | 'desc';
  page?: number;
  page_size?: number;
}

function buildRankingsParams(q: RankingsQuery): string {
  const params = new URLSearchParams();
  if (q.search) params.set('search', q.search);
  if (q.risk_category) params.set('risk_category', q.risk_category);
  if (q.sort_by) params.set('sort_by', q.sort_by);
  if (q.sort_dir) params.set('sort_dir', q.sort_dir);
  if (q.page) params.set('page', String(q.page));
  if (q.page_size) params.set('page_size', String(q.page_size));
  const str = params.toString();
  return str ? `?${str}` : '';
}

export const api = {
  health: () => requestJson<HealthResponse>('/api/health'),
  overview: () => requestJson<OverviewResponse>('/api/overview'),
  rankings: (query: RankingsQuery = {}) =>
    requestJson<RankingsResponse>(`/api/rankings${buildRankingsParams(query)}`),
  rankingsExportUrl: (query: RankingsQuery = {}) =>
    `${API_BASE}/api/rankings/export${buildRankingsParams(query)}`,
  transformer: (id: string) =>
    requestJson<TransformerProfileResponse>(`/api/transformers/${encodeURIComponent(id)}`),
  submitInspection: (
    id: string,
    payload: {
      priority: 'Critical' | 'High' | 'Medium' | 'Low' | 'Deferred';
      status?: string;
      recommended_action?: string;
      inspector_name?: string;
      notes?: string;
    },
  ) =>
    requestJson<InspectionRecord>(`/api/transformers/${encodeURIComponent(id)}/inspection`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  analytics: () => requestJson<AnalyticsResponse>('/api/analytics'),
  model: () => requestJson<ModelResponse>('/api/model'),
  predict: () =>
    requestJson<PredictResponse>('/api/predict', {
      method: 'POST',
      body: JSON.stringify({}),
    }),
  dataSummary: () => requestJson<DataSummaryResponse>('/api/data/summary'),
  uploadData: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return requestJson<DataUploadResponse>('/api/data/upload', {
      method: 'POST',
      body: form,
    });
  },
  auditLogs: (limit = 100) => requestJson<AuditLogItem[]>(`/api/audit-logs?limit=${limit}`),
};

export function downloadCsvFromRows(filename: string, rows: Array<Record<string, unknown>>) {
  if (!rows.length) return;
  const headers = Array.from(
    rows.reduce((set, row) => {
      Object.keys(row).forEach((k) => set.add(k));
      return set;
    }, new Set<string>()),
  );
  const escape = (val: unknown) => {
    if (val === null || val === undefined) return '';
    const str = typeof val === 'object' ? JSON.stringify(val) : String(val);
    return /[",\n\r]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
  };
  const csv = [headers.join(','), ...rows.map((r) => headers.map((h) => escape(r[h])).join(','))].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
