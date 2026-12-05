import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Shield, Lock, Mail, ArrowRight, UserCheck, ShieldAlert, AlertCircle, Cpu } from 'lucide-react';

export const Login: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(email, password);
      navigate('/');
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((d: any) => d.msg).join(', ')
        : typeof detail === 'string'
        ? detail
        : 'Invalid email or password. Please verify credentials.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const fillManagerCredentials = () => {
    setEmail('manager@coldguard.ai');
    setPassword('Manager@123');
    setError(null);
  };

  const fillAdminCredentials = () => {
    setEmail('admin@coldguard.ai');
    setPassword('Admin@123');
    setError(null);
  };

  return (
    <div className="flex min-h-screen bg-[#070B14] text-slate-100">
      {/* Left Control Room Showcase */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between border-r border-slate-400/15 bg-[#0A101F] p-12 relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_left,_rgba(6,182,212,0.14),_transparent_55%)] pointer-events-none"></div>
        <div className="relative z-10">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-500/15 border border-cyan-400/30 text-cyan-400">
              <Shield className="h-6 w-6" />
            </div>
            <div>
              <span className="font-bold text-xl tracking-tight text-white">COLDGUARD AI</span>
              <span className="ml-2 rounded bg-cyan-500/15 border border-cyan-500/30 px-2 py-0.5 font-mono text-[10px] font-semibold text-cyan-300">
                CONTROL ROOM v2.0
              </span>
            </div>
          </div>

          <div className="mt-16 max-w-lg">
            <div className="font-mono text-xs uppercase tracking-widest text-cyan-400 mb-3">
              Autonomous Cold Chain Telemetry & Rescue
            </div>
            <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl leading-tight">
              Smart Cold-Chain Monitoring & Real-Time Route Rescue.
            </h1>
            <p className="mt-4 text-sm leading-relaxed text-slate-400">
              Deterministic Arrhenius potency tracking (<span className="font-mono text-slate-300">k = A·exp(-Ea/RT)</span>), live OSRM highway routing along NH-275, Isolation Forest sensor trust gating, and SHAP-explained rescue protocols.
            </p>
          </div>
        </div>

        <div className="relative z-10 space-y-4">
          <div className="rounded-xl border border-slate-400/15 bg-[#0F172A]/85 p-5 backdrop-blur-md">
            <div className="flex items-center gap-2 font-mono text-xs font-bold text-cyan-300">
              <Cpu className="h-4 w-4 text-cyan-400" />
              <span>ACTIVE CONTROL CAPABILITIES</span>
            </div>
            <ul className="mt-3 space-y-2 text-xs text-slate-300">
              <li className="flex items-start gap-2">
                <span className="text-cyan-400 font-mono">[01]</span>
                <span><strong className="text-white">Dual-Mode Rescue:</strong> OSRM Cold-Hub Diversion vs. Dead-Zone Stranded Survival (PCM +35% & Peer Truck Relay).</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-cyan-400 font-mono">[02]</span>
                <span><strong className="text-white">Arrhenius Digital Twin:</strong> Live potency % & What-If scenario simulation across Biologics, Vaccines & Dairy.</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-cyan-400 font-mono">[03]</span>
                <span><strong className="text-white">ESG & SLA Adjudication:</strong> Verifiable SHA-256 audit hashes, CO2e prevented & fault liability ledger.</span>
              </li>
            </ul>
          </div>
          <div className="font-mono text-[11px] text-slate-500">
            &copy; 2026 COLDGUARD AI SYSTEMS &bull; ZERO PAID API DEPENDENCIES
          </div>
        </div>
      </div>

      {/* Right Login Console */}
      <div className="flex flex-1 flex-col justify-center px-6 py-12 sm:px-12 lg:px-20">
        <div className="mx-auto w-full max-w-md rounded-2xl border border-slate-400/15 bg-[#0F172A]/90 p-8 shadow-2xl">
          <div className="lg:hidden flex items-center gap-3 mb-6">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-400/30 text-cyan-400">
              <Shield className="h-5 w-5" />
            </div>
            <span className="font-bold text-xl text-white">COLDGUARD AI</span>
          </div>

          <h2 className="text-xl font-bold tracking-tight text-white">
            Operator Authentication
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Sign in with JWT credentials to access corridor command & rescue dispatch.
          </p>

          {error && (
            <div className="mt-4 flex items-center gap-2 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
              <AlertCircle className="h-4 w-4 flex-shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
          )}

          <div className="mt-6 space-y-2">
            <div className="font-mono text-[10px] font-bold uppercase tracking-wider text-slate-500">
              Quick Access Demo Credentials
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={fillManagerCredentials}
                className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-400/20 bg-slate-800/70 px-3 py-2 text-xs font-semibold text-slate-200 hover:border-cyan-400/50 hover:bg-cyan-500/10 hover:text-cyan-300 transition"
              >
                <UserCheck className="h-3.5 w-3.5 text-cyan-400" />
                <span>Manager Demo</span>
              </button>
              <button
                type="button"
                onClick={fillAdminCredentials}
                className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-400/20 bg-slate-800/70 px-3 py-2 text-xs font-semibold text-slate-200 hover:border-indigo-400/50 hover:bg-indigo-500/10 hover:text-indigo-300 transition"
              >
                <UserCheck className="h-3.5 w-3.5 text-indigo-400" />
                <span>Admin Demo</span>
              </button>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300">Email Address</label>
              <div className="relative mt-1">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-500">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="manager@coldguard.ai"
                  className="block w-full rounded-lg border border-slate-400/20 bg-[#070B14] py-2.5 pl-10 pr-3 font-mono text-xs text-slate-100 placeholder:text-slate-600 focus:border-cyan-500 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300">Password</label>
              <div className="relative mt-1">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-500">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="block w-full rounded-lg border border-slate-400/20 bg-[#070B14] py-2.5 pl-10 pr-3 font-mono text-xs text-slate-100 placeholder:text-slate-600 focus:border-cyan-500 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="mt-2 flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-600 py-2.5 text-xs font-bold text-white shadow-lg shadow-cyan-900/40 hover:bg-cyan-500 focus:outline-none disabled:opacity-50 transition"
            >
              <span>{loading ? 'AUTHENTICATING...' : 'ENTER CONTROL ROOM'}</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </form>

          <div className="mt-6 rounded-lg bg-[#070B14]/80 p-3 font-mono text-[11px] text-slate-400 border border-slate-400/15">
            <div className="text-slate-300 font-semibold mb-1">Seeded Operators:</div>
            <div>Admin: admin@coldguard.ai / Admin@123</div>
            <div>Manager: manager@coldguard.ai / Manager@123</div>
          </div>
        </div>
      </div>
    </div>
  );
};
