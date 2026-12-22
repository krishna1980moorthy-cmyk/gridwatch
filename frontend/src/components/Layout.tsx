import React, { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Brain,
  Cpu,
  Database,
  LayoutDashboard,
  ListOrdered,
  Menu,
  Settings,
  X,
  Zap,
} from 'lucide-react';
import { api } from '../lib/api';
import type { HealthResponse } from '../types/api';

interface NavItem {
  num: string;
  label: string;
  to: string;
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
  accent: string;
}

const NAV_ITEMS: NavItem[] = [
  { num: '01', label: 'Overview', to: '/', icon: LayoutDashboard, accent: '#315FEA' },
  { num: '02', label: 'Transformer Ranking', to: '/ranking', icon: ListOrdered, accent: '#F07836' },
  { num: '03', label: 'Transformer Profiles', to: '/transformers', icon: Activity, accent: '#27966B' },
  { num: '04', label: 'Analytics', to: '/analytics', icon: BarChart3, accent: '#A78BFA' },
  { num: '05', label: 'AI Predictions', to: '/predictions', icon: Brain, accent: '#315FEA' },
  { num: '06', label: 'Model Performance', to: '/model', icon: Cpu, accent: '#27966B' },
  { num: '07', label: 'Data Management', to: '/data', icon: Database, accent: '#F07836' },
  { num: '08', label: 'Settings', to: '/settings', icon: Settings, accent: '#73766F' },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    let mounted = true;
    api
      .health()
      .then((res) => {
        if (mounted) {
          setHealth(res);
          setHealthError(false);
        }
      })
      .catch(() => {
        if (mounted) setHealthError(true);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const isOnline = Boolean(health && !healthError);
  const isDatasetReady = Boolean(health?.dataset_available);

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[#FFFFFF] border-r border-[#DDDCD3]">
      {/* Brand header */}
      <div className="px-6 pt-7 pb-6 border-b border-[#DDDCD3]">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div
              className="flex h-9 w-9 items-center justify-center rounded-[10px] text-white"
              style={{ backgroundColor: '#315FEA' }}
            >
              <Zap className="h-5 w-5" strokeWidth={2.2} />
            </div>
            <div>
              <div
                className="text-[17px] font-bold tracking-[-0.03em] text-[#202522] leading-none"
                style={{ fontFamily: 'var(--font-display)' }}
              >
                GRIDWATCH
              </div>
              <div className="mt-1 font-mono text-[10px] uppercase tracking-[0.08em] text-[#73766F]">
                Odisha DT Intelligence
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="lg:hidden rounded-lg p-1.5 text-[#73766F] hover:bg-[#F7F5EF] hover:text-[#202522]"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
      </div>

      {/* Numbered navigation */}
      <nav className="flex-1 overflow-y-auto px-3.5 py-5 space-y-1">
        <div className="px-3 pb-2 font-mono text-[10px] uppercase tracking-[0.1em] text-[#73766F]">
          Workspace Index
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive =
            item.to === '/'
              ? location.pathname === '/'
              : location.pathname.startsWith(item.to);
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={`group flex items-center gap-3 rounded-[10px] px-3 py-2.5 text-[13.5px] font-medium transition-colors border ${
                isActive
                  ? 'bg-[#F7F5EF] text-[#202522] border-[#DDDCD3]'
                  : 'border-transparent text-[#555852] hover:bg-[#F7F5EF]/70 hover:text-[#202522]'
              }`}
            >
              <span
                className="font-mono text-[11px] font-semibold w-5 shrink-0"
                style={{ color: isActive ? item.accent : '#73766F' }}
              >
                {item.num}
              </span>
              <Icon
                className="h-4 w-4 shrink-0"
                strokeWidth={isActive ? 2.2 : 1.75}
              />
              <span className="truncate">{item.label}</span>
              {isActive && (
                <span
                  className="ml-auto h-2 w-2 rounded-full shrink-0"
                  style={{ backgroundColor: item.accent }}
                />
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Honest live backend status footer */}
      <div className="p-4 border-t border-[#DDDCD3] bg-[#F7F5EF]/60">
        <div className="rounded-[10px] border border-[#DDDCD3] bg-white px-3.5 py-3">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] uppercase tracking-[0.08em] text-[#73766F]">
              API Status
            </span>
            <span className="flex items-center gap-1.5 font-mono text-[10px] font-medium">
              <span
                className="h-2 w-2 rounded-full"
                style={{
                  backgroundColor: healthError
                    ? '#D94B49'
                    : isOnline && isDatasetReady
                      ? '#27966B'
                      : isOnline
                        ? '#F07836'
                        : '#F2D36B',
                }}
              />
              <span className="text-[#202522]">
                {healthError
                  ? 'OFFLINE'
                  : isOnline && isDatasetReady
                    ? 'ONLINE'
                    : isOnline
                      ? 'LIMITED'
                      : 'CHECKING'}
              </span>
            </span>
          </div>
          <div className="mt-1.5 font-mono text-[11px] text-[#73766F] truncate">
            127.0.0.1:8000
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#F7F5EF] text-[#202522] flex">
      {/* Desktop persistent sidebar */}
      <aside className="hidden lg:block lg:w-[272px] lg:shrink-0 lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile drawer overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-[#202522]/30"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-[272px] max-w-[85vw] h-full">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Mobile topbar */}
        <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 bg-[#FFFFFF] border-b border-[#DDDCD3]">
          <div className="flex items-center gap-2.5">
            <div
              className="flex h-8 w-8 items-center justify-center rounded-[8px] text-white"
              style={{ backgroundColor: '#315FEA' }}
            >
              <Zap className="h-4 w-4" strokeWidth={2.2} />
            </div>
            <span
              className="text-[16px] font-bold tracking-[-0.03em]"
              style={{ fontFamily: 'var(--font-display)' }}
            >
              GRIDWATCH
            </span>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="rounded-lg border border-[#DDDCD3] p-2 text-[#202522] bg-[#F7F5EF]"
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>
        </header>

        <main className="flex-1 w-full max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-10 py-6 lg:py-9">
          {children}
        </main>
      </div>
    </div>
  );
}
