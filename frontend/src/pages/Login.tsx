import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Shield, Lock, Mail, ArrowRight, UserCheck, ShieldAlert, AlertCircle } from 'lucide-react';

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
      const msg = Array.isArray(detail) ? detail.map((d: any) => d.msg).join(', ') : (typeof detail === 'string' ? detail : 'Invalid email or password. Please verify credentials.');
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
    <div className="flex min-h-screen bg-[#F8FAFC]">
      {/* Left Branding Showcase */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-slate-900 p-12 text-white relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-blue-900/40 via-slate-900 to-slate-950 z-0"></div>
        <div className="relative z-10">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600 shadow-lg shadow-blue-500/30">
              <Shield className="h-6 w-6 text-white" />
            </div>
            <div>
              <span className="font-bold text-xl tracking-tight">ColdGuard</span>
              <span className="ml-2 rounded bg-blue-500/20 px-2 py-0.5 text-xs font-semibold text-blue-300">AI ENTERPRISE</span>
            </div>
          </div>
          <div className="mt-16 max-w-md">
            <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
              Uncertainty-Aware Cold Chain Rescue Intelligence.
            </h1>
            <p className="mt-4 text-sm leading-relaxed text-slate-300">
              Continuous thermal forecasting, Arrhenius/Q10 kinetic product condition budgeting, and automated geospatial cold-storage diversion along the Bengaluru-Mysuru corridor.
            </p>
          </div>
        </div>

        <div className="relative z-10 space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 backdrop-blur-sm">
            <div className="flex items-center gap-2 text-xs font-bold text-blue-400">
              <ShieldAlert className="h-4 w-4" />
              <span>Three Unique Supply Chain Capabilities</span>
            </div>
            <ul className="mt-2 space-y-1.5 text-xs text-slate-300">
              <li>&bull; <strong className="text-white">Predictive Rescue:</strong> 4-option trade-off with verified capacity facility diversion.</li>
              <li>&bull; <strong className="text-white">DPCB Engine:</strong> Cumulative degree-hours & Arrhenius equivalent shelf-life decay proxy.</li>
              <li>&bull; <strong className="text-white">Sensor Trust:</strong> Physical violation & Isolation Forest anomaly gating.</li>
            </ul>
          </div>
          <div className="text-xs text-slate-500">
            &copy; 2026 ColdGuard AI Technologies. Zero external API dependency.
          </div>
        </div>
      </div>

      {/* Right Login Form */}
      <div className="flex flex-1 flex-col justify-center px-6 py-12 sm:px-12 lg:px-20">
        <div className="mx-auto w-full max-w-md">
          <div className="lg:hidden flex items-center gap-3 mb-8">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Shield className="h-5 w-5" />
            </div>
            <span className="font-bold text-xl text-slate-900">ColdGuard AI</span>
          </div>

          <h2 className="text-2xl font-bold tracking-tight text-slate-900">
            Operations Portal Login
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Sign in to access real-time corridor monitoring, ML predictions, and rescue workflows.
          </p>

          {error && (
            <div className="mt-4 flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
              <AlertCircle className="h-4 w-4 flex-shrink-0 text-rose-600" />
              <span>{error}</span>
            </div>
          )}

          {/* Quick Demo Fill Buttons */}
          <div className="mt-6 space-y-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Fast Demonstration Access
            </div>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={fillManagerCredentials}
                className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:border-blue-400 hover:bg-blue-50/50 hover:text-blue-700 transition"
              >
                <UserCheck className="h-3.5 w-3.5 text-blue-600" />
                <span>Fill Manager Demo</span>
              </button>
              <button
                type="button"
                onClick={fillAdminCredentials}
                className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:border-blue-400 hover:bg-blue-50/50 hover:text-blue-700 transition"
              >
                <UserCheck className="h-3.5 w-3.5 text-indigo-600" />
                <span>Fill Admin Demo</span>
              </button>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Email Address</label>
              <div className="relative mt-1">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-400">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="manager@coldguard.ai"
                  className="block w-full rounded-lg border border-slate-200 bg-white py-2.5 pl-10 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 shadow-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Password</label>
              <div className="relative mt-1">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-400">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢"
                  className="block w-full rounded-lg border border-slate-200 bg-white py-2.5 pl-10 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 shadow-sm"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="mt-2 flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 py-2.5 text-xs font-semibold text-white shadow-md shadow-blue-500/20 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-60 transition"
            >
              <span>{loading ? 'Authenticating...' : 'Sign In to Operations Portal'}</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </form>

          <div className="mt-8 rounded-lg bg-slate-100 p-3 text-[11px] text-slate-600 border border-slate-200">
            <span className="font-semibold text-slate-800">Pre-seeded Accounts:</span>
            <div className="mt-1 flex justify-between">
              <span>Admin: <code className="text-slate-900">admin@coldguard.ai</code> / <code className="text-slate-900">Admin@123</code></span>
            </div>
            <div className="mt-0.5 flex justify-between">
              <span>Manager: <code className="text-slate-900">manager@coldguard.ai</code> / <code className="text-slate-900">Manager@123</code></span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

