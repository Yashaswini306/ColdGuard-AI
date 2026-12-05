import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Shield, RefreshCw, LogOut, CheckCircle2, Radio, Cpu } from 'lucide-react';
import { endpoints } from '../api';

interface NavbarProps {
  onTickExecuted?: () => void;
  unacknowledgedAlertsCount?: number;
}

export const Navbar: React.FC<NavbarProps> = ({ onTickExecuted }) => {
  const { user, logout } = useAuth();
  const [isSimulating, setIsSimulating] = useState(false);
  const [tickMessage, setTickMessage] = useState<string | null>(null);

  const handleManualTick = async () => {
    setIsSimulating(true);
    setTickMessage(null);
    try {
      const res = await endpoints.triggerSimulatorTick();
      const count = res.data.processed_shipments;
      setTickMessage(`TICK #${res.data.tick_count} • ${count} REEFERS SYNCED`);
      if (onTickExecuted) onTickExecuted();
      setTimeout(() => setTickMessage(null), 4000);
    } catch (err) {
      console.error('Tick simulation failed', err);
    } finally {
      setIsSimulating(false);
    }
  };

  return (
    <header className="no-print sticky top-0 z-30 flex h-14 w-full items-center justify-between border-b border-slate-400/15 bg-[#0F172A]/90 backdrop-blur-md px-5">
      <div className="flex items-center gap-3">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-400/30 text-cyan-400">
          <Shield className="h-4 w-4" />
        </div>
        <div className="flex items-center gap-2.5">
          <span className="font-bold text-sm tracking-wide text-slate-100">COLDGUARD AI</span>
          <span className="rounded bg-cyan-500/10 border border-cyan-500/30 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300">
            CTRL-ROOM v2.0
          </span>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {tickMessage && (
          <div className="hidden lg:flex items-center gap-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 px-3 py-1 font-mono text-[11px] font-medium text-emerald-300">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
            <span>{tickMessage}</span>
          </div>
        )}

        <div className="hidden md:flex items-center gap-2 rounded-lg border border-slate-400/15 bg-slate-900/80 px-2.5 py-1 font-mono text-[11px] text-slate-300">
          <Radio className="h-3 w-3 text-emerald-400 animate-pulse" />
          <span>NH-275 BLR-MYS CORRIDOR</span>
        </div>

        <button
          onClick={handleManualTick}
          disabled={isSimulating}
          className="flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/15 px-3 py-1.5 font-mono text-[11px] font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50"
          title="Advance corridor telemetry tick & run Arrhenius + XGBoost + SHAP"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isSimulating ? 'animate-spin' : ''}`} />
          <span>{isSimulating ? 'SYNCING...' : 'TELEMETRY TICK'}</span>
        </button>

        <div className="flex items-center gap-2.5 border-l border-slate-400/15 pl-3">
          <div className="hidden text-right sm:block">
            <div className="text-xs font-semibold text-slate-200">{user?.full_name || 'Operations Lead'}</div>
            <div className="font-mono text-[10px] text-slate-400 uppercase">{user?.role || 'MANAGER'}</div>
          </div>
          <button
            onClick={logout}
            className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-400/15 bg-slate-900/60 text-slate-400 transition hover:border-rose-500/40 hover:bg-rose-500/10 hover:text-rose-400"
            title="Sign Out"
          >
            <LogOut className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </header>
  );
};
