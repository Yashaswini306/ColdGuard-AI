import React, { useEffect, useState } from 'react';
import { endpoints } from '../api';
import { Leaf, IndianRupee, Zap, ShieldCheck, Copy, Check, Scale } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';

export const EsgLedger: React.FC = () => {
  const [ledger, setLedger] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [copiedHash, setCopiedHash] = useState<string | null>(null);

  useEffect(() => {
    endpoints
      .getEsgLedger()
      .then((res) => setLedger(res.data))
      .catch((err) => console.error('Failed to load ESG Ledger', err))
      .finally(() => setLoading(false));
  }, []);

  const copyHash = (hash: string) => {
    navigator.clipboard.writeText(hash);
    setCopiedHash(hash);
    setTimeout(() => setCopiedHash(null), 2000);
  };

  if (loading || !ledger) {
    return (
      <div className="flex h-96 items-center justify-center font-mono text-xs text-emerald-300">
        COMPILING ESG CARBON & SLA ADJUDICATION LEDGER...
      </div>
    );
  }

  const { summary, root_cause_breakdown, sla_liability_ledger } = ledger;
  const chartData = Object.entries(root_cause_breakdown || {}).map(([name, count]) => ({
    name,
    count: Number(count),
  }));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
          <Leaf className="h-5 w-5 text-emerald-400" />
          <span>ESG, Carbon & Delivery & Compliance Log</span>
        </h1>
        <p className="text-xs text-slate-400">
          Prevented food/pharma waste emissions (CO2e), rescued cargo equity (₹), eco-cycling energy savings, and cryptographic SLA fault adjudication.
        </p>
      </div>

      {/* Executive ESG KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="control-panel rounded-xl p-4 border-emerald-500/30">
          <div className="flex items-center justify-between text-emerald-300">
            <span className="font-mono text-[10px] font-bold uppercase">CO2e Emissions Prevented</span>
            <Leaf className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {summary.total_co2e_prevented_kg.toLocaleString()} <span className="text-sm text-emerald-400">kg</span>
          </div>
          <div className="mt-1 font-mono text-[10px] text-slate-400">
            Avoided spoilage & cold re-manufacturing
          </div>
        </div>

        <div className="control-panel rounded-xl p-4 border-cyan-500/30">
          <div className="flex items-center justify-between text-cyan-300">
            <span className="font-mono text-[10px] font-bold uppercase">Rescued Cargo Equity</span>
            <IndianRupee className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            ₹{summary.rescued_cargo_value_inr.toLocaleString('en-IN')}
          </div>
          <div className="mt-1 font-mono text-[10px] text-slate-400">
            {summary.total_interventions_executed} verified rescue interventions
          </div>
        </div>

        <div className="control-panel rounded-xl p-4 border-amber-500/25">
          <div className="flex items-center justify-between text-amber-300">
            <span className="font-mono text-[10px] font-bold uppercase">Eco-Cycling Energy Saved</span>
            <Zap className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {summary.eco_cycling_energy_saved_kwh} <span className="text-sm text-amber-300">kWh</span>
          </div>
          <div className="mt-1 font-mono text-[10px] text-slate-400">
            +{summary.grid_carbon_offset_kg} kg grid CO2 offset
          </div>
        </div>

        <div className="control-panel rounded-xl p-4">
          <div className="flex items-center justify-between text-slate-300">
            <span className="font-mono text-[10px] font-bold uppercase">Audited SLA Events</span>
            <Scale className="h-4 w-4 text-indigo-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {summary.sla_incidents_audited}
          </div>
          <div className="mt-1 font-mono text-[10px] text-indigo-300">
            SHA-256 tamper-evident ledger
          </div>
        </div>
      </div>

      {/* Root-Cause Chart + Liability Breakdown */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="lg:col-span-4 control-panel rounded-xl p-4">
          <div className="font-mono text-xs font-bold uppercase text-cyan-300 mb-3">
            Excursion Root-Cause Attribution
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 15 }}>
                <XAxis type="number" allowDecimals={false} tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis type="category" dataKey="name" width={145} tick={{ fill: '#CBD5E1', fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0F172A',
                    border: '1px solid rgba(148,163,184,0.2)',
                    borderRadius: '8px',
                    fontSize: '11px',
                  }}
                />
                <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                  {chartData.map((_, idx) => (
                    <Cell key={idx} fill={['#F43F5E', '#F59E0B', '#38BDF8', '#A855F7'][idx % 4]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Automated SLA Fault Liability Table */}
        <div className="lg:col-span-8 control-panel rounded-xl overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-400/15 px-5 py-3.5">
            <div className="flex items-center gap-2 font-mono text-xs font-bold text-white">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <span>AUTOMATED SLA FAULT LIABILITY & SHA-256 AUDIT LEDGER</span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-xs">
              <thead className="bg-[#0A101F] text-[10px] text-slate-400 uppercase border-b border-slate-400/15">
                <tr>
                  <th className="py-3 px-4">Unit</th>
                  <th className="py-3 px-4">Root Cause</th>
                  <th className="py-3 px-4">Liable Party</th>
                  <th className="py-3 px-4">Potency</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">SHA-256 Digest</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-400/10">
                {sla_liability_ledger.map((row: any) => (
                  <tr key={row.shipment_id} className="hover:bg-slate-800/40">
                    <td className="py-3 px-4">
                      <div className="font-bold text-white">{row.tracking_code}</div>
                      <div className="text-[10px] text-slate-500">{row.product_name}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="rounded bg-amber-500/15 border border-amber-500/30 px-2 py-0.5 text-[10px] font-bold text-amber-300">
                        {row.root_cause}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      <div>{row.liable_party}</div>
                      <div className="text-[10px] text-slate-500">{row.sla_clause}</div>
                    </td>
                    <td className="py-3 px-4 font-bold text-cyan-300">{row.remaining_potency_pct}%</td>
                    <td className="py-3 px-4">
                      <span
                        className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                          row.adjudication_status === 'RESCUED_MITIGATED'
                            ? 'bg-emerald-500/20 text-emerald-300'
                            : row.adjudication_status === 'SLA_BREACH_REVIEW'
                            ? 'bg-rose-500/20 text-rose-300'
                            : 'bg-cyan-500/20 text-cyan-300'
                        }`}
                      >
                        {row.adjudication_status}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <button
                        onClick={() => copyHash(row.sha256_audit_hash)}
                        className="flex items-center gap-1.5 rounded bg-[#070B14] border border-slate-700 px-2 py-1 text-[10px] text-cyan-300 hover:border-cyan-400"
                        title={row.sha256_audit_hash}
                      >
                        <span>{row.sha256_audit_hash.slice(0, 12)}...</span>
                        {copiedHash === row.sha256_audit_hash ? (
                          <Check className="h-3 w-3 text-emerald-400" />
                        ) : (
                          <Copy className="h-3 w-3 text-slate-400" />
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
