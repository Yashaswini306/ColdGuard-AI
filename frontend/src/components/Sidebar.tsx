import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Radar,
  Cpu,
  ShieldAlert,
  FileSpreadsheet,
  Leaf,
  Activity,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navItems = [
    {
      to: '/',
      label: 'Corridor Command',
      sub: 'Live NH-275 OSRM Tactical Map',
      icon: Radar,
    },
    {
      to: '/shipments',
      label: 'Fleet & Thermal Digital Twin',
      sub: 'Shelf-Life & What-If Simulator',
      icon: Cpu,
    },
    {
      to: '/rescue',
      label: 'Autonomous Rescue Center',
      sub: 'Mode A Diversion & Mode B Survival',
      icon: ShieldAlert,
      badge: 'DUAL-MODE',
    },
    {
      to: '/analytics',
      label: 'Dataset Analyzer & Calibration',
      sub: 'Kaggle CSV + Per-Row SHAP',
      icon: FileSpreadsheet,
    },
    {
      to: '/esg',
      label: 'ESG, Carbon & SLA Ledger',
      sub: 'CO2e, ₹ Value & SHA-256 Audit',
      icon: Leaf,
    },
  ];

  return (
    <aside className="no-print w-64 flex-shrink-0 border-r border-slate-400/15 bg-[#0A101F] flex flex-col justify-between select-none">
      <div className="p-3.5 space-y-5">
        <div>
          <div className="px-2.5 font-mono text-[10px] font-bold uppercase tracking-widest text-slate-500">
            Control Room Modules
          </div>
          <nav className="mt-2.5 space-y-1.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    `group flex flex-col rounded-xl px-3 py-2.5 transition-all border ${
                      isActive
                        ? 'bg-cyan-500/10 border-cyan-500/35 text-cyan-200 shadow-lg shadow-cyan-950/30'
                        : 'border-transparent text-slate-400 hover:bg-slate-800/40 hover:text-slate-200 hover:border-slate-400/15'
                    }`
                  }
                >
                  <div className="flex items-center gap-2.5">
                    <Icon className="h-4 w-4 flex-shrink-0" />
                    <span className="text-xs font-semibold tracking-tight">{item.label}</span>
                    {item.badge && (
                      <span className="ml-auto rounded bg-rose-500/20 border border-rose-500/40 px-1.5 py-0.5 font-mono text-[9px] font-bold text-rose-300">
                        {item.badge}
                      </span>
                    )}
                  </div>
                  <div className="pl-6.5 mt-0.5 text-[10px] text-slate-500 group-hover:text-slate-400 pl-[26px]">
                    {item.sub}
                  </div>
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="rounded-xl border border-slate-400/15 bg-[#0F172A]/80 p-3.5">
          <div className="flex items-center gap-2 font-mono text-[11px] font-bold text-cyan-300">
            <Activity className="h-3.5 w-3.5 text-cyan-400" />
            <span>PREDICTION ENGINE</span>
          </div>
          <p className="mt-1.5 text-[11px] leading-relaxed text-slate-400">
            Arrhenius <span className="font-mono text-slate-300">k = A·exp(-Ea/RT)</span> coupled with OSRM road ETAs, XGBoost 30m forecasts, and SHAP TreeExplainer.
          </p>
        </div>
      </div>

      <div className="border-t border-slate-400/15 p-3.5">
        <div className="flex items-center justify-between font-mono text-[11px] text-slate-400">
          <span>OSRM & ML STATUS</span>
          <span className="flex items-center gap-1.5 font-semibold text-emerald-400">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
            ARMED
          </span>
        </div>
        <div className="mt-1 font-mono text-[10px] text-slate-500">
          NH-275 &bull; BLR &rarr; MYS CORRIDOR
        </div>
      </div>
    </aside>
  );
};
