export function formatNumber(val: number | null | undefined, digits = 0): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return new Intl.NumberFormat('en-IN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(val);
}

export function formatScore(val: number | null | undefined, digits = 4): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return val.toFixed(digits);
}

export function formatPercent(val: number | null | undefined, digits = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  const pct = val <= 1 && val >= 0 ? val * 100 : val;
  return `${pct.toFixed(digits)}%`;
}

export function formatDateTime(val: string | null | undefined): string {
  if (!val) return '—';
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return String(val);
  return d.toLocaleString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function getRiskColor(category: string | null | undefined): string {
  const c = (category || '').toLowerCase();
  if (c.includes('critical')) return '#D94B49';
  if (c.includes('high')) return '#F07836';
  if (c.includes('medium') || c.includes('moderate')) return '#F2D36B';
  if (c.includes('low')) return '#27966B';
  if (c.includes('blocked')) return '#D94B49';
  return '#73766F';
}

export function getRiskTextColor(category: string | null | undefined): string {
  const c = (category || '').toLowerCase();
  if (c.includes('medium') || c.includes('moderate')) return '#202522';
  return '#FFFFFF';
}

export const CHART_PALETTE = [
  '#315FEA', // blue
  '#F07836', // orange
  '#27966B', // green
  '#A78BFA', // lavender
  '#D94B49', // red
  '#F2D36B', // yellow
];

export const RISK_POLICY_DEFAULT = [
  { category: 'Critical', range: 'Ranks 1–20', color: '#D94B49', textColor: '#FFFFFF', action: 'Immediate field inspection priority' },
  { category: 'High', range: 'Ranks 21–50', color: '#F07836', textColor: '#FFFFFF', action: 'Schedule preventive inspection within 7 days' },
  { category: 'Medium', range: 'Ranks 51–120', color: '#F2D36B', textColor: '#202522', action: 'Enhanced monitoring on next cycle' },
  { category: 'Low', range: 'Ranks 121–329', color: '#27966B', textColor: '#FFFFFF', action: 'Routine operational cadence' },
];
