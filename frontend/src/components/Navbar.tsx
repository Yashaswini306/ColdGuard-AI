import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Shield, Bell, RefreshCw, LogOut, CheckCircle2, AlertTriangle, Truck } from 'lucide-react';
import { endpoints } from '../api';

interface NavbarProps {
  onTickExecuted?: () => void;
  unacknowledgedAlertsCount?: number;
}

export const Navbar: React.FC<NavbarProps> = ({ onTickExecuted, unacknowledgedAlertsCount = 0 }) => {
  const { user, logout } = useAuth();
  const [isSimulating, setIsSimulating] = useState(false);
  const [tickMessage, setTickMessage] = useState<string | null>(null);

  const handleManualTick = async () => {
    setIsSimulating(true);
    setTickMessage(null);
    try {
      const res = await endpoints.triggerSimulatorTick();
      const count = res.data.processed_shipments;
      setTickMessage(`Tick #${res.data.tick_count}: Updated ${count} active corridor reefers.`);
      if (onTickExecuted) {
        onTickExecuted();
      }
      setTimeout(() => setTickMessage(null), 4000);
    } catch (err) {
      console.error('Tick simulation failed', err);
    } finally {
      setIsSimulating(false);
    }
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-[#E2E8F0] bg-white px-6 shadow-sm">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-600 text-white shadow-md shadow-blue-500/20">
          <Shield className="h-6 w-6" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="font-bold text-lg tracking-tight text-slate-900">ColdGuard</span>
            <span className="rounded bg-blue-100 px-1.5 py-0.5 text-[11px] font-semibold text-blue-700">AI ENTERPRISE</span>
          </div>
          <p className="text-[11px] font-medium text-slate-500 hidden sm:block">
            Uncertainty-Aware Predictive Cold Chain Intelligence
          </p>
        </div>
      </div>

      <div className="flex items-center gap-4">
        {tickMessage && (
          <div className="hidden lg:flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 border border-emerald-200 animate-fade-in">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
            <span>{tickMessage}</span>
          </div>
        )}

        {/* Live Simulator Stepper */}
        <button
          onClick={handleManualTick}
          disabled={isSimulating}
          className="flex items-center gap-2 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-60 shadow-sm"
          title="Simulate 1-minute forward telemetry step with live ML inference & DPCB calculation"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isSimulating ? 'animate-spin' : ''}`} />
          <span className="hidden sm:inline">Simulate Telemetry Tick</span>
          <span className="sm:hidden">Tick</span>
        </button>

        {/* Corridor Status Badge */}
        <div className="hidden md:flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600">
          <div className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></div>
          <span>NH-275 BLR-MYS Corridor Active</span>
        </div>

        {/* Alert Bell */}
        <div className="relative">
          <a
            href="/alerts"
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-600 transition hover:bg-slate-50 hover:text-slate-900"
          >
            <Bell className="h-4 w-4" />
            {unacknowledgedAlertsCount > 0 && (
              <span className="absolute -top-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white shadow-sm">
                {unacknowledgedAlertsCount}
              </span>
            )}
          </a>
        </div>

        {/* User Info & Logout */}
        <div className="flex items-center gap-3 border-l border-slate-200 pl-4">
          <div className="hidden text-right md:block">
            <div className="text-xs font-semibold text-slate-900">{user?.full_name || 'Operations Lead'}</div>
            <div className="text-[10px] text-slate-500 uppercase tracking-wider">{user?.role || 'Logistics'}</div>
          </div>
          <button
            onClick={logout}
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-500 transition hover:bg-rose-50 hover:text-rose-600"
            title="Sign Out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
