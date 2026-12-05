import React, { useEffect, useState } from 'react';
import { endpoints } from '../api';
import {
  UploadCloud,
  FileSpreadsheet,
  Sliders,
  CheckCircle2,
  AlertTriangle,
  BarChart3,
  Cpu,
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

export const DatasetAnalyzer: React.FC = () => {
  const [cargoProfile, setCargoProfile] = useState('vaccines');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [selectedRowIdx, setSelectedRowIdx] = useState<number>(0);
  const [mlMetrics, setMlMetrics] = useState<any>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    endpoints
      .getMlMetrics()
      .then((res) => setMlMetrics(res.data))
      .catch(() => {});
  }, []);

  const handleAnalyzeFile = async (fileToUpload: File, profileOverride?: string) => {
    setUploading(true);
    setError(null);
    try {
      const res = await endpoints.uploadDataset(fileToUpload, profileOverride || cargoProfile);
      setAnalysis(res.data);
      setSelectedRowIdx(0);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Dataset analysis failed. Verify CSV/XLSX format.');
    } finally {
      setUploading(false);
    }
  };

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setSelectedFile(file);
      handleAnalyzeFile(file);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file) {
      setSelectedFile(file);
      handleAnalyzeFile(file);
    }
  };

  const handleLoadSampleKaggleCsv = () => {
    const sampleCsv = [
      'Timestamp,IoT Temperature,humidity,Vehicle GPS Latitude,Vehicle GPS Longitude,Ambient Temperature,Risk Classification',
      '2026-12-05 08:00:00,3.4,54.2,12.9716,77.5946,28.5,Low Risk',
      '2026-12-05 08:15:00,3.8,55.0,12.8980,77.4820,29.1,Low Risk',
      '2026-12-05 08:30:00,4.5,56.1,12.8016,77.3828,30.4,Low Risk',
      '2026-12-05 08:45:00,6.2,58.5,12.7209,77.2799,31.8,Moderate Risk',
      '2026-12-05 09:00:00,8.7,62.0,12.6518,77.2089,33.0,High Risk',
      '2026-12-05 09:15:00,10.9,66.4,12.5844,77.0450,33.6,High Risk',
      '2026-12-05 09:30:00,24.5,35.0,12.5218,76.8951,34.1,High Risk',
      '2026-12-05 09:45:00,7.4,59.0,12.4181,76.6947,32.5,Moderate Risk',
    ].join('\n');

    const blob = new Blob([sampleCsv], { type: 'text/csv' });
    const file = new File([blob], 'kaggle_cold_chain_sample.csv', { type: 'text/csv' });
    setSelectedFile(file);
    handleAnalyzeFile(file);
  };

  const selectedRow = analysis?.predictions?.[selectedRowIdx];
  const rowShapData = selectedRow?.shap_factors
    ? Object.entries(selectedRow.shap_factors).map(([feat, val]: [string, any]) => ({
        feature: feat.replace(/_/g, ' '),
        value: Number(val),
      }))
    : [];

  const holdout = mlMetrics?.benchmark_metrics?.holdout_validation;
  const kaggleBench = mlMetrics?.benchmark_metrics?.kaggle_external_benchmark;

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
            <FileSpreadsheet className="h-5 w-5 text-cyan-400" />
            <span>Dataset Analyzer & Cargo Calibration</span>
          </h1>
          <p className="text-xs text-slate-400">
            Upload Kaggle or fleet CSV/XLSX logs for auto-mapped feature engineering, statistical summaries, and row-by-row SHAP attribution.
          </p>
        </div>

        <button
          onClick={handleLoadSampleKaggleCsv}
          className="rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3.5 py-2 font-mono text-xs font-bold text-cyan-200 hover:bg-cyan-500/25 transition"
        >
          Load Sample Kaggle Telemetry CSV
        </button>
      </div>

      {/* Upload + Calibration Bar */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
          className="lg:col-span-7 control-panel rounded-xl p-5 border-dashed border-2 border-cyan-500/30 hover:border-cyan-400/60 transition flex flex-col items-center justify-center text-center"
        >
          <UploadCloud className="h-8 w-8 text-cyan-400 mb-2" />
          <div className="text-xs font-bold text-white">
            Drag & drop CSV or Excel (.xlsx) cold-chain telemetry
          </div>
          <p className="mt-1 font-mono text-[10px] text-slate-400">
            Auto-maps: IoT Temperature, humidity, Vehicle GPS Lat/Lng, Timestamp, Risk Classification
          </p>
          <label className="mt-3 cursor-pointer rounded-lg bg-cyan-600 px-4 py-1.5 font-mono text-xs font-bold text-white hover:bg-cyan-500 transition">
            <span>{uploading ? 'ANALYZING...' : selectedFile ? `Selected: ${selectedFile.name}` : 'Browse Telemetry File'}</span>
            <input type="file" accept=".csv,.xlsx,.xls" className="hidden" onChange={handleFileInput} />
          </label>
        </div>

        {/* Cargo Thermal Profile Calibration */}
        <div className="lg:col-span-5 control-panel rounded-xl p-5 flex flex-col justify-between space-y-3">
          <div>
            <div className="flex items-center gap-2 font-mono text-xs font-bold text-cyan-300">
              <Sliders className="h-4 w-4" />
              <span>CARGO THERMAL PROFILE CALIBRATION</span>
            </div>
            <select
              value={cargoProfile}
              onChange={(e) => {
                setCargoProfile(e.target.value);
                if (selectedFile) handleAnalyzeFile(selectedFile, e.target.value);
              }}
              className="mt-2.5 block w-full rounded-lg border border-slate-400/20 bg-[#070B14] px-3 py-2 font-mono text-xs text-white focus:border-cyan-500 focus:outline-none"
            >
              <option value="vaccines">Vaccines / Insulin (2°C – 8°C | Ea=68 kJ/mol)</option>
              <option value="biologics">mRNA / Ultra-Cold Biologics (-25°C – -15°C | Ea=85 kJ/mol)</option>
              <option value="dairy">Fresh Dairy / Perishables (1°C – 4°C | Ea=58 kJ/mol)</option>
              <option value="strawberries">Fresh Strawberries (0°C – 4°C | Ea=55 kJ/mol)</option>
            </select>
          </div>

          {holdout && (
            <div className="rounded-lg bg-[#070B14]/80 border border-slate-400/15 p-3 font-mono text-[11px] space-y-1">
              <div className="flex items-center justify-between text-cyan-300 font-bold">
                <span>MODEL BENCHMARK (ml/train.py)</span>
                <Cpu className="h-3.5 w-3.5" />
              </div>
              <div className="grid grid-cols-3 gap-2 pt-1 text-slate-300">
                <div>AUC: <span className="text-emerald-400 font-bold">{holdout.classifier_roc_auc}</span></div>
                <div>R²: <span className="text-cyan-300 font-bold">{holdout.regressor_r2}</span></div>
                <div>MAE: <span className="text-amber-300 font-bold">{holdout.regressor_mae_celsius}°C</span></div>
              </div>
              <div className="text-[10px] text-slate-500">
                External Kaggle Benchmark: {kaggleBench?.status || 'READY'}
              </div>
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 font-mono text-xs text-rose-300">
          {error}
        </div>
      )}

      {analysis && (
        <div className="space-y-5">
          {/* Exact Statistical Summary Table + Sensor Trust Breakdown */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className="lg:col-span-8 control-panel rounded-xl p-4 overflow-x-auto">
              <div className="font-mono text-xs font-bold text-white uppercase mb-3">
                Exact Statistical Summary ({analysis.filename} &bull; {analysis.statistical_summary.total_rows_in_file} Rows)
              </div>
              <table className="w-full text-left font-mono text-xs">
                <thead className="border-b border-slate-400/15 text-[10px] text-slate-400 uppercase">
                  <tr>
                    <th className="py-2 pr-3">Metric</th>
                    <th className="py-2 px-3">Min</th>
                    <th className="py-2 px-3">Median</th>
                    <th className="py-2 px-3">Mean</th>
                    <th className="py-2 px-3">Max</th>
                    <th className="py-2 px-3">Std Dev</th>
                    <th className="py-2 pl-3">Breaches / Anomalies</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-400/10 text-slate-200">
                  <tr>
                    <td className="py-2.5 pr-3 font-bold text-cyan-300">Temperature (°C)</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.temperature.min}°C</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.temperature.median}°C</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.temperature.mean}°C</td>
                    <td className="py-2.5 px-3 text-rose-400 font-bold">{analysis.statistical_summary.temperature.max}°C</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.temperature.std_dev}</td>
                    <td className="py-2.5 pl-3 text-rose-300 font-bold">
                      {analysis.statistical_summary.temperature.breach_count} Breaches / {analysis.statistical_summary.anomaly_count} Anomalies
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-3 font-bold text-indigo-300">Humidity (% RH)</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.humidity.min}%</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.humidity.median}%</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.humidity.mean}%</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.humidity.max}%</td>
                    <td className="py-2.5 px-3">{analysis.statistical_summary.humidity.std_dev}</td>
                    <td className="py-2.5 pl-3 text-slate-400">Evaluated: {analysis.statistical_summary.evaluated_rows} rows</td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Sensor Trust & Arrhenius Potency Breakdown */}
            <div className="lg:col-span-4 control-panel rounded-xl p-4 space-y-2.5 font-mono text-xs">
              <div className="font-bold text-indigo-300 uppercase">Sensor Trust & Arrhenius Summary</div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="rounded bg-emerald-500/15 border border-emerald-500/30 p-2">
                  <div className="text-[10px] text-slate-400">TRUSTED</div>
                  <div className="text-base font-bold text-emerald-400">
                    {analysis.statistical_summary.sensor_trust_breakdown.TRUSTED || 0}
                  </div>
                </div>
                <div className="rounded bg-amber-500/15 border border-amber-500/30 p-2">
                  <div className="text-[10px] text-slate-400">DEGRADED</div>
                  <div className="text-base font-bold text-amber-300">
                    {analysis.statistical_summary.sensor_trust_breakdown.DEGRADED || 0}
                  </div>
                </div>
                <div className="rounded bg-rose-500/15 border border-rose-500/30 p-2">
                  <div className="text-[10px] text-slate-400">UNRELIABLE</div>
                  <div className="text-base font-bold text-rose-400">
                    {analysis.statistical_summary.sensor_trust_breakdown.UNRELIABLE || 0}
                  </div>
                </div>
              </div>
              <div className="flex justify-between pt-1 text-[11px]">
                <span className="text-slate-400">Arrhenius Potency Left:</span>
                <span className="font-bold text-cyan-300">{analysis.arrhenius_kinetics_summary.remaining_potency_pct}%</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">Avg Sensor Trust Score:</span>
                <span className="font-bold text-white">{analysis.statistical_summary.average_sensor_trust_score}/100</span>
              </div>
            </div>
          </div>

          {/* Interactive Row-by-Row Inspection + Per-Row SHAP Bars */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className="lg:col-span-7 control-panel rounded-xl overflow-hidden">
              <div className="border-b border-slate-400/15 px-4 py-3 font-mono text-xs font-bold text-white">
                ROW-BY-ROW TELEMETRY INSPECTION (CLICK ANY ROW FOR SHAP)
              </div>
              <div className="max-h-80 overflow-y-auto">
                <table className="w-full text-left font-mono text-xs">
                  <thead className="sticky top-0 bg-[#0A101F] text-[10px] text-slate-400 uppercase border-b border-slate-400/15">
                    <tr>
                      <th className="py-2 px-3">#</th>
                      <th className="py-2 px-3">Temp</th>
                      <th className="py-2 px-3">30m Pred</th>
                      <th className="py-2 px-3">Risk</th>
                      <th className="py-2 px-3">Trust</th>
                      <th className="py-2 px-3">Anomaly</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-400/10">
                    {analysis.predictions.map((row: any, idx: number) => (
                      <tr
                        key={row.row}
                        onClick={() => setSelectedRowIdx(idx)}
                        className={`cursor-pointer transition ${
                          selectedRowIdx === idx ? 'bg-cyan-500/15' : 'hover:bg-slate-800/40'
                        }`}
                      >
                        <td className="py-2 px-3 text-slate-400">{row.row}</td>
                        <td className="py-2 px-3 font-bold text-white">{row.current_temp}°C</td>
                        <td className="py-2 px-3 text-cyan-300">{row.predicted_temp_30m}°C</td>
                        <td className="py-2 px-3">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                              row.risk_level === 'CRITICAL'
                                ? 'bg-rose-500/20 text-rose-300'
                                : row.risk_level === 'HIGH'
                                ? 'bg-amber-500/20 text-amber-300'
                                : 'bg-emerald-500/20 text-emerald-300'
                            }`}
                          >
                            {row.risk_level} ({(row.excursion_probability * 100).toFixed(0)}%)
                          </span>
                        </td>
                        <td className="py-2 px-3 text-slate-300">{row.sensor_health_score}</td>
                        <td className="py-2 px-3">
                          {row.sensor_anomaly ? (
                            <span className="text-rose-400 font-bold">OUTLIER</span>
                          ) : (
                            <span className="text-slate-500">OK</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Per-Row SHAP Contribution Bar Chart */}
            <div className="lg:col-span-5 control-panel rounded-xl p-4 flex flex-col">
              <div className="font-mono text-xs font-bold text-cyan-300 uppercase mb-1">
                Row #{selectedRow?.row} SHAP Feature Contributions
              </div>
              <div className="text-[11px] text-slate-400 mb-3">
                Positive bars increase excursion probability; negative bars stabilize cargo.
              </div>
              <div className="h-64 w-full flex-1">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rowShapData} layout="vertical" margin={{ left: 10, right: 15 }}>
                    <XAxis type="number" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                    <YAxis type="category" dataKey="feature" width={120} tick={{ fill: '#CBD5E1', fontSize: 10 }} />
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
                      {rowShapData.map((entry, idx) => (
                        <Cell key={idx} fill={entry.value >= 0 ? '#F43F5E' : '#10B981'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
