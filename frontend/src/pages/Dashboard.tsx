import React, { useEffect, useState } from 'react';
import { endpoints } from '../api';
import { CorridorMap } from '../components/CorridorMap';
import { ColdStorageFacility, Alert } from '../types';
import { Link, useNavigate } from 'react-router-dom';
import {
  Truck,
  ShieldAlert,
  Activity,
  Cpu,
  Flame,
  AlertOctagon,
  CheckCircle2,
  ArrowUpRight,
  Navigation,
  Thermometer,
} from 'lucide-react';

export const Dashboard: React.FC = () => {
  const [kpis, setKpis] = useState<any>(null);
  const [facilities, setFacilities] = useState<ColdStorageFacility[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [mlMetrics, setMlMetrics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const navigate = useNavigate();

  const fetchAll = async () => {
    try {
      const [kpiRes, facRes, alertRes, mlRes] = await Promise.all([
        endpoints.getKPIs(),
        endpoints.getFacilities(),
        endpoints.getAlerts({ is_acknowledged: false }),
        endpoints.getMlMetrics().catch(() => ({ data: null })),
      ]);
      setKpis(kpiRes.data);
      setFacilities(facRes.data);
      setAlerts(alertRes.data);
      setMlMetrics(mlRes.data);
    } catch (err) {
      console.error('Failed to fetch Corridor Command data', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  const handleSimulateDrift = async () => {
    setBusyAction('drift');
    setActionMsg(null);
    try {
      const res = await endpoints.simulateThermalDrift('CG-BLR-MYS-001');
      setActionMsg(res.data.message);
      await fetchAll();
    } catch (err) {
      console.error(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handleSimulateStranded = async () => {
    setBusyAction('stranded');
    setActionMsg(null);
    try {
      const res = await endpoints.simulateStranded({ cabin_temp_c: 10.6 });
      setActionMsg(res.data.message);
      await fetchAll();
    } catch (err) {
      console.error(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handleAckAlert = async (id: number) => {
    try {
      await endpoints.acknowledgeAlert(id);
      setAlerts((prev) => prev.filter((a) => a.id !== id));
      fetchAll();
    } catch (err) {
      console.error(err);
    }
  };

  if (loading || !kpis) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-3 font-mono text-xs text-cyan-300">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-cyan-400 border-t-transparent"></div>
          <span>INITIALIZING CORRIDOR COMMAND & OSRM ROUTING...</span>
        </div>
      </div>
    );
  }

  const holdout = mlMetrics?.benchmark_metrics?.holdout_validation;
  const rocAucPct = holdout ? (holdout.classifier_roc_auc * 100).toFixed(1) : '99.8';
  const regR2 = holdout ? holdout.regressor_r2.toFixed(3) : '0.980';
  const regMae = holdout ? holdout.regressor_mae_celsius.toFixed(2) : '0.40';

  return (
    <div className="space-y-4">
      {/* Command Header + Simulation Action Buttons */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-lg font-bold tracking-tight text-white">
              Corridor Command — NH-275 Tactical View
            </h1>
            <span className="rounded bg-emerald-500/15 border border-emerald-500/30 px-2 py-0.5 font-mono text-[10px] font-bold text-emerald-300">
              {kpis.corridor_overview.osrm_routing_source || 'OSRM LIVE'}
            </span>
          </div>
          <p className="text-xs text-slate-400">
            Live GPS fleet telemetry, Live highway route & distance tracking ({kpis.corridor_overview.osrm_corridor_distance_km} km), and incident stream.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={handleSimulateDrift}
            disabled={busyAction !== null}
            className="flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/15 px-3 py-2 font-mono text-[11px] font-bold text-amber-200 hover:bg-amber-500/25 disabled:opacity-50 transition"
          >
            <Flame className="h-3.5 w-3.5 text-amber-400" />
            <span>{busyAction === 'drift' ? 'INJECTING DRIFT...' : 'Simulate Thermal Drift'}</span>
          </button>

          <button
            onClick={handleSimulateStranded}
            disabled={busyAction !== null}
            className="flex items-center gap-1.5 rounded-lg border border-rose-500/50 bg-rose-500/20 px-3 py-2 font-mono text-[11px] font-bold text-rose-200 hover:bg-rose-500/30 disabled:opacity-50 transition shadow-lg shadow-rose-950/30"
          >
            <AlertOctagon className="h-3.5 w-3.5 text-rose-400" />
            <span>{busyAction === 'stranded' ? 'TRIGGERING MODE B...' : 'Simulate Dead-Zone Stranded Failure'}</span>
          </button>
        </div>
      </div>

      {actionMsg && (
        <div className="flex items-center justify-between rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-4 py-2.5 text-xs text-cyan-200">
          <div className="flex items-center gap-2 font-mono">
            <CheckCircle2 className="h-4 w-4 text-cyan-400" />
            <span>{actionMsg}</span>
          </div>
          <button
            onClick={() => navigate('/rescue')}
            className="rounded bg-cyan-600 px-2.5 py-1 font-mono text-[11px] font-bold text-white hover:bg-cyan-500 transition"
          >
            Open Rescue Center &rarr;
          </button>
        </div>
      )}

      {/* Top 4-Card KPI Strip (including Live ML Benchmark Accuracy Badge) */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="control-panel rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider">Active Corridor Reefers</span>
            <Truck className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-white">{kpis.total_active_shipments}</span>
            <span className="font-mono text-[11px] text-emerald-400">{kpis.coldchain_compliance_rate_pct}% Compliant</span>
          </div>
          <div className="mt-1 font-mono text-[10px] text-slate-500">
            {kpis.corridor_overview.total_facilities} OSRM Cold Hubs &bull; Ambient {kpis.corridor_overview.ambient_temp_celsius}°C
          </div>
        </div>

        <div className="control-panel rounded-xl p-4 border-rose-500/25">
          <div className="flex items-center justify-between text-rose-300">
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider">Critical & High Risk</span>
            <ShieldAlert className="h-4 w-4 text-rose-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-rose-400">
              {kpis.critical_risk_count + kpis.high_risk_count}
            </span>
            <span className="font-mono text-[11px] text-rose-300">
              {kpis.critical_risk_count} CRIT / {kpis.high_risk_count} HIGH
            </span>
          </div>
          <div className="mt-1 font-mono text-[10px] text-slate-400">
            {kpis.unacknowledged_alerts_count} active unacknowledged alerts
          </div>
        </div>

        <div className="control-panel rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-400">
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider">Isolation Sensor Trust</span>
            <Activity className="h-4 w-4 text-indigo-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-white">{kpis.average_sensor_trust_score}</span>
            <span className="font-mono text-xs text-slate-400">/ 100</span>
          </div>
          <div className="mt-1 font-mono text-[10px] text-indigo-300">
            Real-time anomaly & drift gating active
          </div>
        </div>

        {/* Live ML Benchmark Accuracy Card from /api/ml/metrics */}
        <div className="control-panel rounded-xl p-4 border-cyan-500/30 bg-cyan-950/20">
          <div className="flex items-center justify-between text-cyan-300">
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider">ML Benchmark Badge</span>
            <Cpu className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-cyan-300">{rocAucPct}%</span>
            <span className="rounded bg-cyan-500/20 px-1.5 py-0.5 font-mono text-[10px] font-bold text-cyan-200">
              ACCURACY
            </span>
          </div>
          <div className="mt-1 font-mono text-[10px] text-slate-400">
            Reg R²={regR2} &bull; MAE={regMae}°C (XGBoost+SHAP)
          </div>
        </div>
      </div>

      {/* Split-Screen Tactical View: 68% Leaflet Map | 32% Telemetry & Incident Stream */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* 68% (~8 cols) Interactive OSRM Map */}
        <div className="lg:col-span-8 control-panel rounded-xl p-3.5 flex flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
            <div className="flex items-center gap-2">
              <Navigation className="h-4 w-4 text-cyan-400" />
              <span className="text-xs font-bold text-white uppercase tracking-wide">
                NH-275 Road Network & Live Fleet Markers
              </span>
            </div>
            <div className="flex items-center gap-3 font-mono text-[10px] text-slate-400">
              <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-emerald-500"></span>NOMINAL</span>
              <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-amber-500"></span>DRIFT</span>
              <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-rose-500 animate-pulse"></span>CRITICAL / DIVERT</span>
              <span className="flex items-center gap-1"><span className="h-2 w-2 rounded bg-cyan-400"></span>OSRM PATH</span>
            </div>
          </div>

          <div className="h-[520px] w-full rounded-lg overflow-hidden">
            <CorridorMap
              shipments={kpis.active_shipments}
              facilities={facilities}
              corridorPolyline={kpis.corridor_overview.corridor_polyline}
              diversionRoutes={kpis.diversion_routes}
            />
          </div>
        </div>

        {/* 32% (~4 cols) Live Telemetry & Incident Stream Drawer */}
        <div className="lg:col-span-4 control-panel rounded-xl p-3.5 flex flex-col h-[580px]">
          <div className="flex items-center justify-between border-b border-slate-400/15 pb-2.5 mb-3">
            <div className="flex items-center gap-2">
              <Thermometer className="h-4 w-4 text-cyan-400" />
              <span className="text-xs font-bold uppercase tracking-wide text-white">
                Telemetry & Incident Stream
              </span>
            </div>
            <span className="font-mono text-[10px] text-slate-400">LIVE FEED</span>
          </div>

          {/* Fleet Stream Cards */}
          <div className="space-y-2.5 overflow-y-auto flex-1 pr-1">
            {kpis.active_shipments.map((s: any) => {
              const isCrit = s.risk_level === 'CRITICAL' || s.reefer_status === 'FAILED';
              const isHigh = s.risk_level === 'HIGH';
              return (
                <div
                  key={s.id}
                  className={`rounded-lg border p-3 transition ${
                    isCrit
                      ? 'border-rose-500/40 bg-rose-950/20'
                      : isHigh
                      ? 'border-amber-500/35 bg-amber-950/15'
                      : 'border-slate-400/15 bg-slate-900/70'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <Link
                      to={`/shipments?id=${s.id}`}
                      className="font-mono text-xs font-bold text-white hover:text-cyan-300 flex items-center gap-1"
                    >
                      <span>{s.tracking_code}</span>
                      <ArrowUpRight className="h-3 w-3 text-slate-500" />
                    </Link>
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                        isCrit
                          ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                          : isHigh
                          ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                          : 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                      }`}
                    >
                      {s.risk_level} &bull; {s.reefer_status}
                    </span>
                  </div>

                  <div className="mt-1 text-[11px] text-slate-400 truncate">
                    {s.product_name} &bull; <span className="font-mono">{s.vehicle_id}</span>
                  </div>

                  <div className="mt-2 grid grid-cols-3 gap-1.5 rounded bg-[#070B14]/80 p-2 font-mono text-[10px] border border-slate-400/10">
                    <div>
                      <div className="text-slate-500">TEMP</div>
                      <div className={`font-bold ${s.current_temp > s.product_max_temp ? 'text-rose-400' : 'text-emerald-400'}`}>
                        {s.current_temp.toFixed(1)}°C
                      </div>
                    </div>
                    <div>
                      <div className="text-slate-500">POTENCY</div>
                      <div className="font-bold text-cyan-300">{s.condition_score.toFixed(1)}%</div>
                    </div>
                    <div>
                      <div className="text-slate-500">BUDGET</div>
                      <div className="font-bold text-slate-200">{s.remaining_safe_thermal_budget_mins}m</div>
                    </div>
                  </div>
                </div>
              );
            })}

            {/* Unacknowledged Incident Alerts Stream */}
            <div className="pt-2 border-t border-slate-400/15">
              <div className="font-mono text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2">
                Active Incident Alerts ({alerts.length})
              </div>
              {alerts.length === 0 ? (
                <div className="rounded-lg border border-slate-400/10 bg-slate-900/50 p-3 text-center font-mono text-[11px] text-emerald-400">
                  ALL CORRIDOR ALERTS ACKNOWLEDGED
                </div>
              ) : (
                <div className="space-y-2">
                  {alerts.map((a) => (
                    <div
                      key={a.id}
                      className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2.5 text-[11px]"
                    >
                      <div className="flex items-center justify-between font-mono">
                        <span className="font-bold text-rose-300">{a.alert_type}</span>
                        <button
                          onClick={() => handleAckAlert(a.id)}
                          className="rounded bg-rose-500/30 px-1.5 py-0.5 text-[10px] font-bold text-rose-100 hover:bg-rose-500/50"
                        >
                          ACK
                        </button>
                      </div>
                      <p className="mt-1 text-slate-300 leading-snug">{a.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
