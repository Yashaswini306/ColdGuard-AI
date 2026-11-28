import React, { useEffect, useState } from 'react';
import { endpoints } from '../api';
import { DashboardKPIs, ColdStorageFacility, Alert, DPCBComparison } from '../types';
import { CorridorMap } from '../components/CorridorMap';
import {
  Truck,
  ShieldAlert,
  AlertTriangle,
  Activity,
  CheckCircle2,
  TrendingUp,
  Clock,
  Sparkles,
  ArrowUpRight,
  ExternalLink,
  ChevronRight,
  ShieldCheck
} from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell
} from 'recharts';

interface DashboardProps {
  onRefreshTriggered?: () => void;
}

export const Dashboard: React.FC<DashboardProps> = () => {
  const [kpis, setKpis] = useState<DashboardKPIs | null>(null);
  const [facilities, setFacilities] = useState<ColdStorageFacility[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [dpcbDemo, setDpcbDemo] = useState<DPCBComparison | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = async () => {
    try {
      const [kpiRes, facRes, alertRes, dpcbRes] = await Promise.all([
        endpoints.getKPIs(),
        endpoints.getFacilities(),
        endpoints.getAlerts({ is_acknowledged: false }),
        endpoints.getDpcbComparison()
      ]);
      setKpis(kpiRes.data);
      setFacilities(facRes.data);
      setAlerts(alertRes.data);
      setDpcbDemo(dpcbRes.data);
    } catch (err) {
      console.error('Failed to load dashboard data', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const handleAcknowledgeAlert = async (alertId: number) => {
    try {
      await endpoints.acknowledgeAlert(alertId);
      setAlerts((prev) => prev.filter((a) => a.id !== alertId));
      fetchDashboardData();
    } catch (err) {
      console.error('Failed to acknowledge alert', err);
    }
  };

  if (loading || !kpis) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-3 text-slate-500">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-blue-600 border-t-transparent"></div>
          <span className="text-xs font-semibold">Loading Corridor Telemetry & Risk Models...</span>
        </div>
      </div>
    );
  }

  // Risk breakdown chart data
  const riskChartData = [
    { name: 'Nominal Safe', value: kpis.safe_nominal_count, color: '#10B981' },
    { name: 'Elevated Risk', value: kpis.high_risk_count, color: '#F59E0B' },
    { name: 'Critical Excursion', value: kpis.critical_risk_count, color: '#EF4444' },
  ];

  // Temperature preview series
  const tempTrendData = kpis.active_shipments.map((s, idx) => ({
    time: `Reefer ${s.vehicle_id.slice(-4)}`,
    currentTemp: s.current_temp,
    predTemp30m: s.predicted_temp_30m,
    maxSafe: s.product_max_temp
  }));

  return (
    <div className="space-y-6">
      {/* Top Banner / Headline */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Bengaluru &rarr; Mysuru Expressway Corridor Overview
          </h1>
          <p className="text-xs text-slate-500">
            Real-time multi-shipment telemetry monitoring, thermal drift forecasting, and automated rescue routing.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm">
            Ambient: <span className="text-blue-600 font-bold">{kpis.corridor_overview.ambient_temp_celsius}°C</span>
          </span>
          <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-sm">
            Corridor Depots: <span className="text-slate-900 font-bold">{kpis.corridor_overview.total_facilities}</span>
          </span>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-[11px] font-semibold uppercase tracking-wider">Active Reefers</span>
            <Truck className="h-4 w-4 text-blue-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{kpis.total_active_shipments}</div>
          <div className="mt-1 text-[11px] font-medium text-slate-500">In corridor transit</div>
        </div>

        <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-4 shadow-sm">
          <div className="flex items-center justify-between text-rose-600">
            <span className="text-[11px] font-semibold uppercase tracking-wider">Critical Risk</span>
            <ShieldAlert className="h-4 w-4 text-rose-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-rose-700">{kpis.critical_risk_count}</div>
          <div className="mt-1 text-[11px] font-medium text-rose-600">Action Required</div>
        </div>

        <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4 shadow-sm">
          <div className="flex items-center justify-between text-amber-600">
            <span className="text-[11px] font-semibold uppercase tracking-wider">High Risk</span>
            <AlertTriangle className="h-4 w-4 text-amber-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-amber-700">{kpis.high_risk_count}</div>
          <div className="mt-1 text-[11px] font-medium text-amber-600">Pred. &lt;30m breach</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-[11px] font-semibold uppercase tracking-wider">Compliance</span>
            <TrendingUp className="h-4 w-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{kpis.coldchain_compliance_rate_pct}%</div>
          <div className="mt-1 text-[11px] font-medium text-emerald-600">Cold chain adherence</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-[11px] font-semibold uppercase tracking-wider">Sensor Trust</span>
            <Activity className="h-4 w-4 text-indigo-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{kpis.average_sensor_trust_score}/100</div>
          <div className="mt-1 text-[11px] font-medium text-slate-500">Telemetry fidelity</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-[11px] font-semibold uppercase tracking-wider">Cargo Equity</span>
            <ShieldCheck className="h-4 w-4 text-blue-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">
            ${(kpis.estimated_cargo_equity_protected_usd).toLocaleString()}
          </div>
          <div className="mt-1 text-[11px] font-medium text-emerald-600">Protected value</div>
        </div>
      </div>

      {/* Main Map & Live Visualizer Section */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Interactive Leaflet Map */}
        <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-4 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <span className="font-bold text-sm text-slate-900">Corridor Route & Live Telemetry Pins</span>
              <span className="rounded bg-blue-100 px-2 py-0.5 text-[10px] font-semibold text-blue-700">
                NH-275 EXPRESSWAY
              </span>
            </div>
            <div className="flex items-center gap-4 text-xs">
              <span className="flex items-center gap-1.5 text-slate-600">
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500"></span> Normal
              </span>
              <span className="flex items-center gap-1.5 text-slate-600">
                <span className="h-2.5 w-2.5 rounded-full bg-amber-500"></span> Warning
              </span>
              <span className="flex items-center gap-1.5 text-slate-600">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-500"></span> Critical Excursion
              </span>
              <span className="flex items-center gap-1.5 text-slate-600">
                <span className="h-2.5 w-2.5 rounded bg-slate-900"></span> Cold Storage Hub
              </span>
            </div>
          </div>

          <div className="h-[420px] w-full rounded-lg overflow-hidden border border-slate-200">
            <CorridorMap shipments={kpis.active_shipments} facilities={facilities} />
          </div>
        </div>

        {/* Risk Breakdown & Live Alerts Column */}
        <div className="space-y-4 flex flex-col justify-between">
          {/* Risk Pie Chart */}
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
              Corridor Risk Distribution
            </div>
            <div className="h-40 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={riskChartData}
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={65}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {riskChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center text-xs mt-1 border-t border-slate-100 pt-2">
              <div>
                <div className="font-bold text-emerald-600">{kpis.safe_nominal_count}</div>
                <div className="text-[10px] text-slate-400">Normal</div>
              </div>
              <div>
                <div className="font-bold text-amber-600">{kpis.high_risk_count}</div>
                <div className="text-[10px] text-slate-400">High Risk</div>
              </div>
              <div>
                <div className="font-bold text-rose-600">{kpis.critical_risk_count}</div>
                <div className="text-[10px] text-slate-400">Critical</div>
              </div>
            </div>
          </div>

          {/* Unacknowledged Alerts Widget */}
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm flex-1 flex flex-col">
            <div className="flex items-center justify-between mb-2">
              <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Actionable Alerts ({alerts.length})
              </div>
              <Link to="/alerts" className="text-[11px] font-semibold text-blue-600 hover:underline">
                View All
              </Link>
            </div>

            <div className="space-y-2 flex-1 overflow-y-auto max-h-[190px]">
              {alerts.length === 0 ? (
                <div className="flex h-32 items-center justify-center text-xs text-slate-400">
                  <CheckCircle2 className="h-4 w-4 mr-1 text-emerald-500" />
                  All active corridor alerts resolved.
                </div>
              ) : (
                alerts.slice(0, 3).map((alert) => (
                  <div
                    key={alert.id}
                    className="rounded-lg border border-rose-100 bg-rose-50/60 p-2.5 text-xs text-rose-900 space-y-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[11px] uppercase tracking-wide text-rose-700">
                        {alert.alert_type}
                      </span>
                      <button
                        onClick={() => handleAcknowledgeAlert(alert.id)}
                        className="rounded bg-rose-200 px-1.5 py-0.5 text-[10px] font-semibold text-rose-800 hover:bg-rose-300 transition"
                      >
                        Ack
                      </button>
                    </div>
                    <p className="text-[11px] leading-snug line-clamp-2">{alert.message}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* DPCB Isothermal Demonstration Callout (Unique Feature 2) */}
      {dpcbDemo && (
        <div className="rounded-xl border border-blue-200 bg-gradient-to-r from-blue-50/80 via-white to-indigo-50/60 p-5 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-bold text-blue-900 mb-1">
            <Sparkles className="h-4 w-4 text-blue-600" />
            <span>Feature Highlight: Dynamic Product Condition Budget (DPCB) Isothermal Principle</span>
          </div>
          <p className="text-xs leading-relaxed text-slate-700">
            {dpcbDemo.scientific_narrative}
          </p>
          <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs">
              <div className="font-bold text-slate-900">Shipment A (Ideal Past Chilling)</div>
              <div className="text-slate-500 text-[11px]">Instantaneous Temp: 5.0°C &bull; Degree-Hours: 0.0</div>
              <div className="mt-1 font-semibold text-emerald-600">
                Condition Score: {dpcbDemo.shipment_a.condition_score}% ({dpcbDemo.shipment_a.remaining_shelf_life_hours}h life left)
              </div>
            </div>
            <div className="rounded-lg border border-amber-200 bg-amber-50/40 p-3 text-xs">
              <div className="font-bold text-slate-900">Shipment B (Prior Thermal Creep)</div>
              <div className="text-slate-500 text-[11px]">Instantaneous Temp: 5.0°C &bull; Degree-Hours: {dpcbDemo.shipment_b.cumulative_degree_hours} °C&middot;h</div>
              <div className="mt-1 font-semibold text-amber-700">
                Condition Score: {dpcbDemo.shipment_b.condition_score}% ({dpcbDemo.shipment_b.remaining_shelf_life_hours}h life left &bull; {dpcbDemo.remaining_budget_gap_hours}h lost!)
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Active Corridor Shipments Table */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <h3 className="font-bold text-sm text-slate-900">Active Expressway Shipments</h3>
            <p className="text-xs text-slate-500">Live reefer sensors, ML 30-min predictions, and condition health</p>
          </div>
          <Link
            to="/shipments"
            className="flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
          >
            <span>Full Manifest</span>
            <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-3 px-6">Tracking Code</th>
                <th className="py-3 px-4">Cargo & Vehicle</th>
                <th className="py-3 px-4">Current Temp</th>
                <th className="py-3 px-4">Safe Range</th>
                <th className="py-3 px-4">Predicted 30m</th>
                <th className="py-3 px-4">Excursion Risk</th>
                <th className="py-3 px-4">DPCB Budget</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-6 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {kpis.active_shipments.map((s) => {
                const isExcursion = s.current_temp > s.product_max_temp;
                return (
                  <tr key={s.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3 px-6 font-bold text-slate-900">
                      <Link to={`/shipments/${s.id}`} className="hover:text-blue-600 transition">
                        {s.tracking_code}
                      </Link>
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-semibold text-slate-800">{s.product_name}</div>
                      <div className="text-[11px] text-slate-400">{s.vehicle_id}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`font-bold ${isExcursion ? 'text-rose-600' : 'text-slate-900'}`}>
                        {s.current_temp.toFixed(1)}°C
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-500">
                      {s.product_min_temp}°C &ndash; {s.product_max_temp}°C
                    </td>
                    <td className="py-3 px-4 font-semibold text-slate-800">
                      {s.predicted_temp_30m.toFixed(1)}°C
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          s.risk_level === 'CRITICAL'
                            ? 'bg-rose-100 text-rose-700'
                            : s.risk_level === 'HIGH'
                            ? 'bg-amber-100 text-amber-700'
                            : 'bg-emerald-100 text-emerald-700'
                        }`}
                      >
                        {s.risk_level} ({(s.excursion_probability * 100).toFixed(0)}%)
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-1.5">
                        <div className="w-12 bg-slate-200 rounded-full h-1.5 overflow-hidden">
                          <div
                            className={`h-1.5 rounded-full ${
                              s.condition_score >= 80 ? 'bg-emerald-500' : s.condition_score >= 50 ? 'bg-amber-500' : 'bg-rose-500'
                            }`}
                            style={{ width: `${s.condition_score}%` }}
                          ></div>
                        </div>
                        <span className="font-semibold text-slate-700">{s.condition_score.toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`text-[11px] font-semibold ${s.status === 'REROUTED' ? 'text-blue-600 font-bold' : 'text-slate-600'}`}>
                        {s.status}
                      </span>
                    </td>
                    <td className="py-3 px-6 text-right">
                      <Link
                        to={`/shipments/${s.id}`}
                        className="inline-flex items-center gap-1 rounded bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-blue-600 hover:text-white transition"
                      >
                        <span>Telemetry</span>
                        <ArrowUpRight className="h-3 w-3" />
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
