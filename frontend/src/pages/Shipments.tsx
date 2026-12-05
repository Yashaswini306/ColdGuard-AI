import React, { useEffect, useState } from 'react';
import { endpoints } from '../api';
import { Shipment } from '../types';
import { CreateShipmentModal } from '../components/CreateShipmentModal';
import { useSearchParams } from 'react-router-dom';
import {
  Cpu,
  Plus,
  ThermometerSnowflake,
  Activity,
  Sliders,
  FileBadge2,
  ShieldCheck,
  AlertTriangle,
  X,
  Printer,
  QrCode,
  CheckCircle2,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ReferenceLine,
  CartesianGrid,
} from 'recharts';

export const Shipments: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [twinData, setTwinData] = useState<any>(null);
  const [whatIfData, setWhatIfData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [isDeployOpen, setIsDeployOpen] = useState(false);
  const [isCertModalOpen, setIsCertModalOpen] = useState(false);

  // Interactive What-If Sliders
  const [trafficDelayMins, setTrafficDelayMins] = useState(0);
  const [ambientSpikeC, setAmbientSpikeC] = useState(0);
  const [ecoCycling, setEcoCycling] = useState(false);
  const [simulatingWhatIf, setSimulatingWhatIf] = useState(false);

  const loadShipments = async () => {
    try {
      const res = await endpoints.getShipments();
      setShipments(res.data);
      const paramId = Number(searchParams.get('id'));
      if (paramId && res.data.some((s: Shipment) => s.id === paramId)) {
        setSelectedId(paramId);
      } else if (res.data.length > 0 && !selectedId) {
        setSelectedId(res.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load shipments', err);
    } finally {
      setLoading(false);
    }
  };

  const loadDigitalTwin = async (id: number) => {
    try {
      const res = await endpoints.getDigitalTwin(id);
      setTwinData(res.data);
      setWhatIfData(null);
      setTrafficDelayMins(0);
      setAmbientSpikeC(0);
      setEcoCycling(false);
    } catch (err) {
      console.error('Failed to load Digital Twin', err);
    }
  };

  useEffect(() => {
    loadShipments();
  }, []);

  useEffect(() => {
    if (selectedId) {
      loadDigitalTwin(selectedId);
    }
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    if (trafficDelayMins === 0 && ambientSpikeC === 0 && !ecoCycling) {
      setWhatIfData(null);
      return;
    }
    const timer = setTimeout(async () => {
      setSimulatingWhatIf(true);
      try {
        const res = await endpoints.runWhatIfKinetics({
          shipment_id: selectedId,
          traffic_delay_mins: trafficDelayMins,
          ambient_heat_spike_c: ambientSpikeC,
          eco_cycling_enabled: ecoCycling,
        });
        setWhatIfData(res.data);
      } catch (err) {
        console.error('What-If kinetics recalculation failed', err);
      } finally {
        setSimulatingWhatIf(false);
      }
    }, 180);

    return () => clearTimeout(timer);
  }, [selectedId, trafficDelayMins, ambientSpikeC, ecoCycling]);

  const activeKinetics = whatIfData || twinData?.arrhenius_kinetics;

  if (loading) {
    return (
      <div className="flex h-96 items-center justify-center font-mono text-xs text-cyan-300">
        LOADING FLEET DIGITAL TWIN WORKSTATION...
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header + Vehicle Selector Bar */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
            <Cpu className="h-5 w-5 text-cyan-400" />
            <span>Fleet & Thermal Digital Twin Workstation</span>
          </h1>
          <p className="text-xs text-slate-400">
            Multi-zone compartment sensors, live shelf-life forecast curves, and live What-If scenario physics.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          {twinData && (
            <button
              onClick={() => setIsCertModalOpen(true)}
              className="flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-2 font-mono text-[11px] font-bold text-emerald-200 hover:bg-emerald-500/25 transition"
            >
              <FileBadge2 className="h-3.5 w-3.5 text-emerald-400" />
              <span>Export Compliance Certificate (PDF/QR)</span>
            </button>
          )}
          <button
            onClick={() => setIsDeployOpen(true)}
            className="flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-2 font-mono text-[11px] font-bold text-white hover:bg-cyan-500 transition"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Deploy Unit</span>
          </button>
        </div>
      </div>

      {/* Vehicle Selector Strip */}
      <div className="control-panel rounded-xl p-2.5 flex items-center gap-2 overflow-x-auto">
        <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-slate-500 px-2 flex-shrink-0">
          SELECT UNIT:
        </span>
        {shipments.map((s) => {
          const active = s.id === selectedId;
          return (
            <button
              key={s.id}
              onClick={() => {
                setSelectedId(s.id);
                setSearchParams({ id: String(s.id) });
              }}
              className={`flex items-center gap-2 rounded-lg px-3 py-2 font-mono text-xs transition flex-shrink-0 border ${
                active
                  ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-200 font-bold'
                  : 'bg-slate-900/60 border-slate-400/10 text-slate-400 hover:text-slate-200'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  s.reefer_status === 'CRITICAL' || s.reefer_status === 'FAILED'
                    ? 'bg-rose-500 animate-pulse'
                    : s.reefer_status === 'DEGRADED'
                    ? 'bg-amber-400'
                    : 'bg-emerald-400'
                }`}
              ></span>
              <span>{s.tracking_code}</span>
              <span className="text-[10px] text-slate-500">({s.product?.name?.split(' ')[0]})</span>
            </button>
          );
        })}
      </div>

      {twinData && activeKinetics && (
        /* 3-Column Physics Workstation */
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          {/* LEFT COLUMN (3 cols): Multi-Zone Compartments + Isolation Forest Sensor Trust */}
          <div className="lg:col-span-3 space-y-4">
            <div className="control-panel rounded-xl p-4 space-y-3">
              <div className="flex items-center justify-between border-b border-slate-400/15 pb-2">
                <span className="font-mono text-[11px] font-bold uppercase text-cyan-300 flex items-center gap-1.5">
                  <ThermometerSnowflake className="h-3.5 w-3.5" /> Multi-Zone Reefers
                </span>
                <span className="font-mono text-[10px] text-slate-400">{twinData.shipment.vehicle_id}</span>
              </div>

              {/* Zone A: Chilled */}
              <div className="rounded-lg border border-slate-400/15 bg-[#070B14]/80 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-slate-300">Chilled Zone A</span>
                  <span
                    className={`font-mono text-[10px] font-bold px-1.5 py-0.5 rounded ${
                      twinData.zones.chilled_zone.status === 'BREACH'
                        ? 'bg-rose-500/20 text-rose-300'
                        : twinData.zones.chilled_zone.status === 'WARNING'
                        ? 'bg-amber-500/20 text-amber-300'
                        : 'bg-emerald-500/20 text-emerald-300'
                    }`}
                  >
                    {twinData.zones.chilled_zone.status}
                  </span>
                </div>
                <div className="mt-2 flex items-baseline justify-between font-mono">
                  <span className="text-2xl font-bold text-white">{twinData.zones.chilled_zone.temp_c}°C</span>
                  <span className="text-xs text-slate-400">RH {twinData.zones.chilled_zone.humidity_pct}%</span>
                </div>
                <div className="mt-1 font-mono text-[10px] text-slate-500">
                  Target: {twinData.zones.chilled_zone.target_range}
                </div>
              </div>

              {/* Zone B: Frozen / PCM Evaporator */}
              <div className="rounded-lg border border-slate-400/15 bg-[#070B14]/80 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-slate-300">Frozen / PCM Zone B</span>
                  <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300">
                    {twinData.zones.frozen_zone.status}
                  </span>
                </div>
                <div className="mt-2 flex items-baseline justify-between font-mono">
                  <span className="text-2xl font-bold text-cyan-300">{twinData.zones.frozen_zone.temp_c}°C</span>
                  <span className="text-xs text-slate-400">RH {twinData.zones.frozen_zone.humidity_pct}%</span>
                </div>
                <div className="mt-1 font-mono text-[10px] text-slate-500">
                  Target: {twinData.zones.frozen_zone.target_range}
                </div>
              </div>
            </div>

            {/* Isolation Forest Sensor Trust Card */}
            <div className="control-panel rounded-xl p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] font-bold uppercase text-indigo-300 flex items-center gap-1.5">
                  <Activity className="h-3.5 w-3.5" /> Isolation Sensor Trust
                </span>
                <span
                  className={`font-mono text-[10px] font-bold px-1.5 py-0.5 rounded ${
                    twinData.sensor_trust.data_quality_status === 'TRUSTED'
                      ? 'bg-emerald-500/20 text-emerald-300'
                      : twinData.sensor_trust.data_quality_status === 'DEGRADED'
                      ? 'bg-amber-500/20 text-amber-300'
                      : 'bg-rose-500/20 text-rose-300'
                  }`}
                >
                  {twinData.sensor_trust.data_quality_status}
                </span>
              </div>

              <div className="flex items-baseline gap-2 font-mono">
                <span className="text-2xl font-bold text-white">{twinData.sensor_trust.sensor_health_score}</span>
                <span className="text-xs text-slate-400">/ 100 &bull; CONFIDENCE: {twinData.sensor_trust.prediction_confidence}</span>
              </div>

              <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                <div
                  className={`h-1.5 ${
                    twinData.sensor_trust.sensor_health_score >= 85
                      ? 'bg-emerald-400'
                      : twinData.sensor_trust.sensor_health_score >= 50
                      ? 'bg-amber-400'
                      : 'bg-rose-500'
                  }`}
                  style={{ width: `${twinData.sensor_trust.sensor_health_score}%` }}
                ></div>
              </div>

              <ul className="space-y-1 pt-1">
                {twinData.sensor_trust.reasons.map((r: string, idx: number) => (
                  <li key={idx} className="text-[11px] text-slate-400 leading-snug">
                    &bull; {r}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* CENTER COLUMN (5 cols): Live Arrhenius Shelf-Life & Potency Decay Curve */}
          <div className="lg:col-span-5 control-panel rounded-xl p-4 flex flex-col justify-between space-y-4">
            <div>
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-bold text-white">
                    Cargo Shelf-Life & Potency Forecast Curve
                  </h3>
                  <p className="font-mono text-[10px] text-slate-400">
                    k(T) = A &middot; exp(-Ea / (R &middot; T_K)) &bull; Ea = {(activeKinetics.activation_energy_j_mol / 1000).toFixed(0)} kJ/mol
                  </p>
                </div>
                {simulatingWhatIf && (
                  <span className="font-mono text-[10px] text-cyan-300 animate-pulse">RECALCULATING...</span>
                )}
              </div>

              {/* Dynamic Readout Tiles */}
              <div className="mt-3 grid grid-cols-3 gap-2.5 font-mono">
                <div className="rounded-lg bg-[#070B14]/80 border border-slate-400/15 p-2.5">
                  <div className="text-[10px] text-slate-500">POTENCY LEFT</div>
                  <div
                    className={`text-lg font-bold ${
                      activeKinetics.remaining_potency_pct < 80 ? 'text-rose-400' : 'text-emerald-400'
                    }`}
                  >
                    {activeKinetics.remaining_potency_pct}%
                  </div>
                </div>
                <div className="rounded-lg bg-[#070B14]/80 border border-slate-400/15 p-2.5">
                  <div className="text-[10px] text-slate-500">THERMAL BUDGET</div>
                  <div className="text-lg font-bold text-cyan-300">
                    {activeKinetics.remaining_safe_thermal_budget_mins}m
                  </div>
                </div>
                <div className="rounded-lg bg-[#070B14]/80 border border-slate-400/15 p-2.5">
                  <div className="text-[10px] text-slate-500">DEGREE-HOURS</div>
                  <div className="text-lg font-bold text-amber-300">
                    {activeKinetics.cumulative_degree_hours} °C·h
                  </div>
                </div>
              </div>
            </div>

            {/* Recharts Potency Horizon */}
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={activeKinetics.decay_curve || []}>
                  <defs>
                    <linearGradient id="potencyGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22D3EE" stopOpacity={0.45} />
                      <stop offset="95%" stopColor="#22D3EE" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="label" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                  <YAxis domain={[60, 100]} tick={{ fill: '#94A3B8', fontSize: 10 }} unit="%" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0F172A',
                      border: '1px solid rgba(148,163,184,0.2)',
                      borderRadius: '8px',
                      fontSize: '11px',
                    }}
                  />
                  <ReferenceLine
                    y={activeKinetics.critical_potency_floor_pct || 75}
                    stroke="#F43F5E"
                    strokeDasharray="4 4"
                    label={{ value: 'CRITICAL FLOOR', fill: '#F43F5E', fontSize: 10 }}
                  />
                  <Area
                    type="monotone"
                    dataKey="remaining_potency_pct"
                    name="Remaining Potency %"
                    stroke="#22D3EE"
                    strokeWidth={2.5}
                    fillOpacity={1}
                    fill="url(#potencyGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            <div className="flex items-center justify-between rounded-lg bg-slate-900/70 border border-slate-400/15 px-3 py-2 font-mono text-[11px]">
              <span className="text-slate-400">Heat Spoilage Speed:</span>
              <span className="font-bold text-amber-300">{activeKinetics.arrhenius_acceleration_x}x baseline</span>
            </div>
          </div>

          {/* RIGHT COLUMN (4 cols): Interactive "What-If" Scenario Simulator */}
          <div className="lg:col-span-4 control-panel rounded-xl p-4 flex flex-col justify-between space-y-4">
            <div className="space-y-4">
              <div className="flex items-center justify-between border-b border-slate-400/15 pb-2">
                <span className="font-mono text-[11px] font-bold uppercase text-cyan-300 flex items-center gap-1.5">
                  <Sliders className="h-3.5 w-3.5" /> Interactive "What-If" Simulator
                </span>
                <button
                  onClick={() => {
                    setTrafficDelayMins(0);
                    setAmbientSpikeC(0);
                    setEcoCycling(false);
                  }}
                  className="font-mono text-[10px] text-slate-400 hover:text-cyan-300"
                >
                  RESET
                </button>
              </div>

              {/* Traffic Delay Slider */}
              <div>
                <div className="flex justify-between text-xs mb-1.5">
                  <span className="text-slate-300 font-medium">NH-275 Traffic Delay</span>
                  <span className="font-mono font-bold text-amber-300">+{trafficDelayMins} min</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={120}
                  step={5}
                  value={trafficDelayMins}
                  onChange={(e) => setTrafficDelayMins(Number(e.target.value))}
                  className="w-full accent-cyan-400 cursor-pointer"
                />
                <div className="flex justify-between font-mono text-[9px] text-slate-500">
                  <span>0m</span><span>60m</span><span>+120m</span>
                </div>
              </div>

              {/* Ambient Heat Spike Slider */}
              <div>
                <div className="flex justify-between text-xs mb-1.5">
                  <span className="text-slate-300 font-medium">Ambient Heat Spike</span>
                  <span className="font-mono font-bold text-rose-400">+{ambientSpikeC}°C</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={15}
                  step={1}
                  value={ambientSpikeC}
                  onChange={(e) => setAmbientSpikeC(Number(e.target.value))}
                  className="w-full accent-rose-400 cursor-pointer"
                />
                <div className="flex justify-between font-mono text-[9px] text-slate-500">
                  <span>+0°C</span><span>+7°C</span><span>+15°C</span>
                </div>
              </div>

              {/* Eco-Cycling Toggle */}
              <div className="flex items-center justify-between rounded-lg border border-slate-400/15 bg-[#070B14]/80 p-3">
                <div>
                  <div className="text-xs font-semibold text-white">Eco-Cycling Compressor Mode</div>
                  <div className="text-[10px] text-slate-400">Modulates duty cycle to save kWh & CO2e</div>
                </div>
                <button
                  type="button"
                  onClick={() => setEcoCycling(!ecoCycling)}
                  className={`relative inline-flex h-6 w-11 items-center rounded-full transition ${
                    ecoCycling ? 'bg-emerald-500' : 'bg-slate-700'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-white transition ${
                      ecoCycling ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
              </div>
            </div>

            {/* Live What-If Delta Readout */}
            <div className="rounded-xl border border-cyan-500/25 bg-cyan-950/20 p-3.5 space-y-2">
              <div className="font-mono text-[10px] font-bold uppercase text-cyan-300">
                {whatIfData ? 'WHAT-IF ARRHENIUS PROJECTION' : 'BASELINE TELEMETRY STATE'}
              </div>
              <div className="grid grid-cols-2 gap-2 font-mono text-xs">
                <div>
                  <div className="text-[10px] text-slate-400">SHELF LIFE LEFT</div>
                  <div className="font-bold text-white">{activeKinetics.remaining_shelf_life_hours} hrs</div>
                </div>
                <div>
                  <div className="text-[10px] text-slate-400">RISK STATUS</div>
                  <div className={`font-bold ${activeKinetics.risk_category === 'OPTIMAL' ? 'text-emerald-400' : 'text-amber-300'}`}>
                    {activeKinetics.risk_category}
                  </div>
                </div>
              </div>
              {whatIfData?.scenario_inputs && (
                <div className="pt-1 border-t border-cyan-500/20 font-mono text-[10px] text-slate-300 flex justify-between">
                  <span>Sim Cabin: {whatIfData.scenario_inputs.effective_cabin_temp_c}°C</span>
                  {whatIfData.scenario_inputs.estimated_energy_saved_kwh > 0 && (
                    <span className="text-emerald-400">
                      +{whatIfData.scenario_inputs.estimated_energy_saved_kwh} kWh saved
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Compliance Certificate (PDF/QR) Modal */}
      {isCertModalOpen && twinData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="w-full max-w-xl rounded-2xl border border-slate-400/25 bg-[#0F172A] p-6 text-slate-100 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-400/15 pb-3 no-print">
              <div className="flex items-center gap-2 font-mono text-xs font-bold text-emerald-300">
                <ShieldCheck className="h-4 w-4" />
                <span>COLDGUARD VERIFIABLE COMPLIANCE CERTIFICATE</span>
              </div>
              <button onClick={() => setIsCertModalOpen(false)} className="text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 space-y-4">
              <div className="flex items-start justify-between gap-4 rounded-xl border border-slate-400/20 bg-[#070B14] p-4">
                <div className="space-y-1.5 text-xs">
                  <div className="font-mono text-[10px] text-cyan-400">BATCH ID: {twinData.compliance_certificate.batch_id}</div>
                  <div className="text-base font-bold text-white">{twinData.shipment.product_name}</div>
                  <div className="text-slate-400">
                    Unit: <span className="font-mono text-slate-200">{twinData.shipment.tracking_code}</span> ({twinData.shipment.vehicle_id})
                  </div>
                  <div className="pt-1">
                    <span
                      className={`rounded px-2 py-0.5 font-mono text-[11px] font-bold ${
                        twinData.compliance_certificate.verdict === 'COMPLIANT_RELEASE'
                          ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                          : 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                      }`}
                    >
                      {twinData.compliance_certificate.verdict}
                    </span>
                  </div>
                </div>

                {/* Deterministic Visual QR Matrix Block */}
                <div className="flex flex-col items-center rounded-lg bg-white p-2 text-slate-900">
                  <QrCode className="h-16 w-16" />
                  <span className="font-mono text-[8px] font-bold mt-1">
                    {twinData.compliance_certificate.sha256_hash.slice(0, 12).toUpperCase()}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 font-mono text-xs">
                <div className="rounded-lg border border-slate-400/15 bg-slate-900/60 p-2.5">
                  <div className="text-[10px] text-slate-500">POTENCY</div>
                  <div className="font-bold text-emerald-400">{twinData.arrhenius_kinetics.remaining_potency_pct}%</div>
                </div>
                <div className="rounded-lg border border-slate-400/15 bg-slate-900/60 p-2.5">
                  <div className="text-[10px] text-slate-500">THERMAL EXPOSURE</div>
                  <div className="font-bold text-amber-300">{twinData.arrhenius_kinetics.cumulative_degree_hours} °C·h</div>
                </div>
                <div className="rounded-lg border border-slate-400/15 bg-slate-900/60 p-2.5">
                  <div className="text-[10px] text-slate-500">SENSOR TRUST</div>
                  <div className="font-bold text-cyan-300">{twinData.sensor_trust.sensor_health_score}/100</div>
                </div>
              </div>

              <div className="rounded-lg border border-slate-400/15 bg-[#070B14] p-3">
                <div className="font-mono text-[10px] text-slate-400 mb-1">CRYPTOGRAPHIC SHA-256 BATCH DIGEST</div>
                <div className="font-mono text-[11px] break-all text-cyan-300">
                  {twinData.compliance_certificate.sha256_hash}
                </div>
              </div>
            </div>

            <div className="mt-5 flex justify-end gap-2 no-print">
              <button
                onClick={() => setIsCertModalOpen(false)}
                className="rounded-lg border border-slate-400/20 px-4 py-2 text-xs font-semibold text-slate-300 hover:bg-slate-800"
              >
                Close
              </button>
              <button
                onClick={() => window.print()}
                className="flex items-center gap-1.5 rounded-lg bg-cyan-600 px-4 py-2 font-mono text-xs font-bold text-white hover:bg-cyan-500"
              >
                <Printer className="h-3.5 w-3.5" />
                <span>Print / Save PDF</span>
              </button>
            </div>
          </div>
        </div>
      )}

      <CreateShipmentModal
        isOpen={isDeployOpen}
        onClose={() => setIsDeployOpen(false)}
        onShipmentCreated={loadShipments}
      />
    </div>
  );
};
