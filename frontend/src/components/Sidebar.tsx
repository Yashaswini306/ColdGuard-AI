import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Truck,
  ShieldAlert,
  Activity,
  BellRing,
  Building2,
  LineChart,
  HelpCircle
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navItems = [
    { to: '/', label: 'Corridor Overview', icon: LayoutDashboard },
    { to: '/shipments', label: 'Active Shipments', icon: Truck },
    { to: '/rescue', label: 'Rescue Intelligence', icon: ShieldAlert, highlight: true },
    { to: '/sensors', label: 'Sensor Trust', icon: Activity },
    { to: '/alerts', label: 'Alerts & Incidents', icon: BellRing },
    { to: '/facilities', label: 'Cold Storage Vaults', icon: Building2 },
    { to: '/analytics', label: 'ML Model Analytics', icon: LineChart },
  ];

  return (
    <aside className="w-64 flex-shrink-0 border-r border-[#E2E8F0] bg-white flex flex-col justify-between select-none">
      <div className="p-4 space-y-6">
        <div>
          <div className="px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Monitoring & Operations
          </div>
          <nav className="mt-2 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-semibold transition-all ${
                      isActive
                        ? 'bg-blue-50 text-blue-700 shadow-sm'
                        : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    } ${item.highlight ? 'border border-blue-200/60' : ''}`
                  }
                >
                  <Icon className="h-4 w-4 flex-shrink-0" />
                  <span>{item.label}</span>
                  {item.highlight && (
                    <span className="ml-auto rounded bg-amber-100 px-1.5 py-0.5 text-[9px] font-bold text-amber-800">
                      AI RESCUE
                    </span>
                  )}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="rounded-xl border border-blue-100 bg-blue-50/60 p-3.5">
          <div className="flex items-center gap-2 text-xs font-bold text-blue-900">
            <ShieldAlert className="h-4 w-4 text-blue-600" />
            <span>Uncertainty-Aware Core</span>
          </div>
          <p className="mt-1.5 text-[11px] leading-relaxed text-blue-800/80">
            Evaluating Isolation Forest telemetry outliers, Arrhenius Q10 kinetic decay budgets, and real-time SHAP risk factors.
          </p>
        </div>
      </div>

      <div className="border-t border-slate-200 p-4">
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>Engine Status</span>
          <span className="flex items-center gap-1 font-semibold text-emerald-600">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500"></span>
            Online
          </span>
        </div>
        <div className="mt-2 text-[10px] text-slate-400">
          ColdGuard AI v1.0.0 &bull; Bengaluru-Mysuru
        </div>
      </div>
    </aside>
  );
};
