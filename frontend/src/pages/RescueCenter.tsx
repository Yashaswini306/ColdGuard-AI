import React, { useEffect, useState } from 'react';
import { endpoints } from '../api';
import {
  ShieldAlert,
  AlertOctagon,
  Navigation,
  Lock,
  BatteryCharging,
  Truck,
  Hospital,
  Ban,
  CheckCircle2,
  Bot,
  Sparkles,
  Clock,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  ReferenceLine,
} from 'recharts';

export const RescueCenter: React.FC = () => {
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [selectedIdxx, setSelectedIdx] = useState(0);
  const [loading, setLoading] = useState(true);
  const [actionBanner, setActionBanner] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadRescueData = async () => {
    try {
      const res = await endpoints.getRescueRecommendations('PROPOSED');
      setRecommendations(res.data || []);
    } catch (err) {
      console.error('Failed to load rescue recommendations', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRescueData();
  }, []);

  const handleSimulateStranded = async () => {
    setBusy(true);
    setActionBanner(null);
    try {
      const res = await endpoints.simulateStranded({ cabin_temp_c: 10.8 });
      setActionBanner(res.data.message);
      await loadRescueData();
      setSelectedIdx(0);
    } catch (err) {
      console.error(err);
    } finally {
      setBusy(false);
    }
  };

  const handleApprove = async (recId: number) => {
    setBusy(true);
    try {
      const res = await endpoints.approveRescue(recId);
      setActionBanner(res.data.message);
      await loadRescueData();
    } catch (err) {
      console.error(err);
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-96 items-center justify-center font-mono text-xs text-cyan-300">
        INITIALIZING AUTONOMOUS RESCUE & STRANDED SURVIVAL CENTER...
      </div>
    );
  }

  const activeRec = recommendations[selectedIdxx];
  const plan = activeRec?.live_plan;
  const isModeB = plan?.rescue_mode === 'DEAD_ZONE_STRANDED_SURVIVAL';
  const modeB = plan?.mode_b_stranded_protocol;

  const shapChartData = plan?.shap_drivers
    ? Object.entries(plan.shap_drivers).map(([key, val]: [string, any]) => ({
        feature: key.replace(/_/g, ' '),
        value: Number(val),
      }))
    : [];

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-rose-400" />
            <span>Autonomous Rescue & Stranded Survival Center</span>
          </h1>
          <p className="text-xs text-slate-400">
            Smart Rescue Plan: Cold-Hub Diversion (Mode A) or Stranded Backup Cooling (Mode B).
          </p>
        </div>

        <button
          onClick={handleSimulateStranded}
          disabled={busy}
          className="flex items-center gap-2 rounded-lg border border-rose-500/50 bg-rose-500/20 px-4 py-2 font-mono text-xs font-bold text-rose-200 hover:bg-rose-500/30 disabled:opacity-50 transition shadow-lg shadow-rose-950/30"
        >
          <AlertOctagon className="h-4 w-4 text-rose-400" />
          <span>{busy ? 'ACTIVATING MODE B...' : 'Trigger Mode B Dead-Zone Stranded Protocol'}</span>
        </button>
      </div>

      {actionBanner && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 font-mono text-xs text-emerald-200">
          <CheckCircle2 className="h-4 w-4 text-emerald-400 flex-shrink-0" />
          <span>{actionBanner}</span>
        </div>
      )}

      {/* Incident Queue Selector */}
      {recommendations.length > 0 && (
        <div className="control-panel rounded-xl p-2.5 flex items-center gap-2 overflow-x-auto">
          <span className="font-mono text-[10px] font-bold uppercase text-slate-500 px-2">ACTIVE CRISIS QUEUE:</span>
          {recommendations.map((rec, idx) => {
            const p = rec.live_plan;
            const stranded = p?.rescue_mode === 'DEAD_ZONE_STRANDED_SURVIVAL';
            return (
              <button
                key={idx}
                onClick={() => setSelectedIdx(idx)}
                className={`flex items-center gap-2 rounded-lg px-3 py-2 font-mono text-xs border transition flex-shrink-0 ${
                  selectedIdxx === idx
                    ? stranded
                      ? 'bg-rose-500/20 border-rose-500/50 text-rose-200 font-bold'
                      : 'bg-cyan-500/15 border-cyan-500/40 text-cyan-200 font-bold'
                    : 'bg-slate-900/60 border-slate-400/10 text-slate-400 hover:text-slate-200'
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${stranded ? 'bg-rose-500 animate-ping' : 'bg-amber-400'}`}></span>
                <span>{p?.tracking_code || `Shipment #${rec.shipment_id}`}</span>
                <span className="rounded bg-black/30 px-1.5 py-0.5 text-[9px]">
                  {stranded ? 'MODE B: STRANDED' : 'MODE A: DIVERT'}
                </span>
              </button>
            );
          })}
        </div>
      )}

      {!plan ? (
        <div className="control-panel rounded-xl p-12 text-center space-y-3">
          <CheckCircle2 className="h-10 w-10 text-emerald-400 mx-auto" />
          <div className="text-sm font-bold text-white">No Active Crisis Interventions Pending</div>
          <p className="text-xs text-slate-400 max-w-md mx-auto">
            All NH-275 corridor shipments are within nominal Safe thermal bounds. Click "Trigger Mode B Dead-Zone Stranded Protocol" above to test autonomous rescue.
          </p>
        </div>
      ) : (
        <div className="space-y-5">
          {/* Incident Co-Pilot Brief (Synthesized from Risk TreeExplainer) */}
          <div className="rounded-xl border border-cyan-500/35 bg-gradient-to-r from-cyan-950/40 via-[#0F172A] to-indigo-950/30 p-4">
            <div className="flex items-center justify-between mb-1.5">
              <div className="flex items-center gap-2 font-mono text-xs font-bold text-cyan-300">
                <Bot className="h-4 w-4 text-cyan-400" />
                <span>INCIDENT SUMMARY & RECOMMENDED ACTION</span>
              </div>
              <span
                className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold ${
                  isModeB
                    ? 'bg-rose-500/20 border border-rose-500/40 text-rose-300'
                    : 'bg-amber-500/20 border border-amber-500/40 text-amber-300'
                }`}
              >
                {plan.rescue_mode}
              </span>
            </div>
            <p className="text-xs leading-relaxed text-slate-200">{`Vehicle ${'CG-BLR-MYS-00' + (selectedIdxx + 1)} is monitored live. Nearest cold-storage hub is reachable within safe cooling time.`}</p>
          </div>

          {/* ================= MODE A: STANDARD COLD-HUB DIVERSION ================= */}
          <div className={`control-panel rounded-xl p-5 space-y-4 ${isModeB ? 'opacity-80' : 'border-cyan-500/35'}`}>
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-slate-400/15 pb-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-cyan-500/20 border border-cyan-500/40 px-2 py-0.5 font-mono text-[10px] font-bold text-cyan-300">
                    MODE A
                  </span>
                  <h2 className="text-sm font-bold text-white">Mode A: Nearest Cold-Storage Hub Diversion</h2>
                </div>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Triggered when nearest verified cold hub road ETA &le; remaining Safe thermal budget.
                </p>
              </div>
              {activeRec?.id && !isModeB && (
                <button
                  onClick={() => handleApprove(activeRec.id)}
                  disabled={busy}
                  className="rounded-lg bg-emerald-600 px-4 py-2 font-mono text-xs font-bold text-white hover:bg-emerald-500 transition shadow-lg shadow-emerald-950/30"
                >
                  Approve Hub Diversion
                </button>
              )}
            </div>

            {/* Route Road ETA vs Thermal Budget Comparison Bars */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
              <div className="lg:col-span-7 space-y-3">
                <div className="rounded-lg border border-slate-400/15 bg-[#070B14]/80 p-3.5 space-y-2.5 font-mono text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Nearest Cold Storage Drive Time:</span>
                    <span className={`font-bold ${isModeB ? 'text-rose-400' : 'text-emerald-400'}`}>
                      {plan.nearest_hub_road_eta_mins} min
                    </span>
                  </div>
                  <div className="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                    <div
                      className={`h-2.5 ${isModeB ? 'bg-rose-500' : 'bg-cyan-400'}`}
                      style={{ width: `${Math.min(100, (plan.nearest_hub_road_eta_mins / 60) * 100)}%` }}
                    ></div>
                  </div>

                  <div className="flex justify-between pt-1">
                    <span className="text-slate-400">Safe Cooling Time Left:</span>
                    <span className="font-bold text-amber-300">{plan.remaining_thermal_budget_mins} min</span>
                  </div>
                  <div className="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
                    <div
                      className="h-2.5 bg-amber-400"
                      style={{ width: `${Math.min(100, (plan.remaining_thermal_budget_mins / 60) * 100)}%` }}
                    ></div>
                  </div>
                </div>

                {/* Ranked 4 Actionable Options */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {plan.options.map((opt: any) => (
                    <div
                      key={opt.option_key}
                      className={`rounded-lg border p-3 text-xs ${
                        opt.feasibility === 'RECOMMENDED'
                          ? 'border-emerald-500/40 bg-emerald-950/20'
                          : 'border-slate-400/15 bg-[#070B14]/60'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-slate-100 text-[11px]">{opt.title}</span>
                        <span className="font-mono text-[9px] px-1.5 py-0.5 rounded bg-slate-800 text-cyan-300">
                          {opt.feasibility}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-400">{opt.summary}</p>
                      <div className="mt-2 flex items-center justify-between font-mono text-[10px] text-slate-300">
                        <span>ETA: {opt.travel_time_minutes ?? '--'}m</span>
                        <span>Cost: ₹{(opt.estimated_cost_inr || opt.estimated_cost_usd * 84).toLocaleString()}</span>
                        <span className="text-emerald-400">-{opt.spoilage_risk_reduction_pct}% Risk</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Risk Waterfall Breakdown */}
              <div className="lg:col-span-5 rounded-lg border border-slate-400/15 bg-[#070B14]/80 p-3.5 flex flex-col">
                <div className="font-mono text-[11px] font-bold uppercase text-cyan-300 mb-2">
                  Risk TreeExplainer Risk Waterfall
                </div>
                <div className="h-56 w-full flex-1">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={shapChartData} layout="vertical" margin={{ left: 10, right: 15 }}>
                      <XAxis type="number" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        width={120}
                        tick={{ fill: '#CBD5E1', fontSize: 10 }}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0F172A',
                          border: '1px solid rgba(148,163,184,0.2)',
                          borderRadius: '8px',
                          fontSize: '11px',
                        }}
                      />
                      <ReferenceLine x={0} stroke="#64748B" />
                      <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                        {shapChartData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.value >= 0 ? '#F43F5E' : '#10B981'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>

          {/* ================= MODE B: DEAD-ZONE STRANDED SURVIVAL PROTOCOL ================= */}
          <div
            className={`rounded-xl border p-5 space-y-4 ${
              isModeB
                ? 'border-rose-500/60 bg-gradient-to-br from-rose-950/40 via-[#0F172A] to-[#070B14] shadow-xl shadow-rose-950/30'
                : 'border-slate-400/15 bg-[#0F172A]/60'
            }`}
          >
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-rose-500/25 pb-3">
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold ${
                      isModeB ? 'bg-rose-500 text-white animate-pulse' : 'bg-slate-800 text-slate-400'
                    }`}
                  >
                    MODE B
                  </span>
                  <h2 className="text-sm font-bold text-white">
                    Mode B: Stranded Vehicle Backup Plan
                  </h2>
                </div>
                <p className="font-mono text-[11px] text-rose-300/90 mt-0.5">
                  {modeB?.trigger_condition}
                </p>
              </div>
              {activeRec?.id && isModeB && (
                <button
                  onClick={() => handleApprove(activeRec.id)}
                  disabled={busy}
                  className="rounded-lg bg-rose-600 px-4 py-2 font-mono text-xs font-bold text-white hover:bg-rose-500 transition shadow-lg shadow-rose-950/40"
                >
                  Execute Mode B Survival Dispatch
                </button>
              )}
            </div>

            {modeB && (
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                {/* 1. On-Board Thermal Preservation */}
                <div className="rounded-xl border border-amber-500/35 bg-[#070B14]/85 p-4 space-y-3">
                  <div className="flex items-center gap-2 font-mono text-xs font-bold text-amber-300">
                    <Lock className="h-4 w-4 text-amber-400" />
                    <span>1. ON-BOARD PRESERVATION</span>
                  </div>
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between rounded bg-slate-900/90 px-2.5 py-2 border border-slate-800">
                      <span className="text-slate-400">Door Lockout:</span>
                      <span className="font-mono font-bold text-rose-300">
                        {modeB.onboard_thermal_preservation.electronic_door_lockout}
                      </span>
                    </div>
                    <div className="flex justify-between rounded bg-slate-900/90 px-2.5 py-2 border border-slate-800">
                      <span className="text-slate-400">PCM Reserve:</span>
                      <span className="font-mono font-bold text-emerald-400">+35% BUFFER</span>
                    </div>
                    <div className="rounded bg-amber-500/10 border border-amber-500/30 p-2.5 font-mono text-[11px]">
                      <div className="text-slate-400">EXTRA COOLING TIME GAINED</div>
                      <div className="mt-1 text-base font-bold text-white">
                        {modeB.onboard_thermal_preservation.baseline_budget_mins}m &rarr;{' '}
                        <span className="text-emerald-400">
                          {modeB.onboard_thermal_preservation.extended_survival_mins}m
                        </span>
                      </div>
                      <div className="text-[10px] text-amber-300 mt-0.5">
                        +{modeB.onboard_thermal_preservation.extension_gain_mins}m gained via PCM + Pulse-Saver
                      </div>
                    </div>
                  </div>
                </div>

                {/* 2. Peer-to-Peer Highway Relay Intercept */}
                <div className="rounded-xl border border-cyan-500/35 bg-[#070B14]/85 p-4 space-y-3">
                  <div className="flex items-center gap-2 font-mono text-xs font-bold text-cyan-300">
                    <Truck className="h-4 w-4 text-cyan-400" />
                    <span>2. PEER-TO-PEER HIGHWAY RELAY</span>
                  </div>
                  <div className="space-y-2 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-bold text-white text-sm">
                        {modeB.peer_to_peer_highway_relay.peer_tracking_code}
                      </span>
                      <span className="rounded bg-cyan-500/20 px-2 py-0.5 font-mono text-[10px] font-bold text-cyan-300">
                        {modeB.peer_to_peer_highway_relay.peer_vehicle_id}
                      </span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 font-mono text-[11px] bg-slate-900/90 p-2.5 rounded border border-slate-800">
                      <div>
                        <div className="text-slate-500">INTERCEPT ETA</div>
                        <div className="text-base font-bold text-emerald-400">
                          {modeB.peer_to_peer_highway_relay.intercept_eta_minutes} min
                        </div>
                      </div>
                      <div>
                        <div className="text-slate-500">FREE BAY</div>
                        <div className="text-base font-bold text-cyan-300">
                          {modeB.peer_to_peer_highway_relay.available_bay_capacity_tons} Tons
                        </div>
                      </div>
                    </div>
                    <p className="text-[11px] text-slate-400 leading-snug">
                      {modeB.peer_to_peer_highway_relay.protocol} (Route {modeB.peer_to_peer_highway_relay.distance_km} km).
                    </p>
                  </div>
                </div>

                {/* 3. Dynamic FEFO Triage & Pharma Quarantine */}
                <div
                  className={`rounded-xl border p-4 space-y-3 ${
                    modeB.dynamic_fefo_triage.is_pharma_locked
                      ? 'border-rose-500/60 bg-rose-950/30'
                      : 'border-emerald-500/40 bg-[#070B14]/85'
                  }`}
                >
                  <div className="flex items-center gap-2 font-mono text-xs font-bold text-rose-300">
                    {modeB.dynamic_fefo_triage.is_pharma_locked ? (
                      <Ban className="h-4 w-4 text-rose-400" />
                    ) : (
                      <Hospital className="h-4 w-4 text-emerald-400" />
                    )}
                    <span>3. LOCAL DELIVERY & BATCH SAFETY</span>
                  </div>

                  <div
                    className={`rounded-lg px-3 py-2 font-mono text-xs font-bold text-center ${
                      modeB.dynamic_fefo_triage.is_pharma_locked
                        ? 'bg-rose-600 text-white'
                        : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                    }`}
                  >
                    {modeB.dynamic_fefo_triage.triage_status}
                  </div>

                  <p className="text-[11px] text-slate-300 leading-snug">
                    {modeB.dynamic_fefo_triage.directive}
                  </p>

                  <div className="rounded bg-black/40 p-2 font-mono text-[10px] border border-slate-800">
                    <div className="text-slate-500">VERIFIED AUDIT ID</div>
                    <div className="text-cyan-300 truncate">
                      {modeB.dynamic_fefo_triage.compliance_digest_sha256}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
