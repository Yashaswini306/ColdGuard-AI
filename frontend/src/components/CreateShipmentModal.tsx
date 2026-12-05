import React, { useState } from 'react';
import { endpoints } from '../api';
import { X, Truck } from 'lucide-react';

interface CreateShipmentModalProps {
  isOpen: boolean;
  onClose: () => void;
  onShipmentCreated: () => void;
}

export const CreateShipmentModal: React.FC<CreateShipmentModalProps> = ({
  isOpen,
  onClose,
  onShipmentCreated,
}) => {
  const [trackingCode, setTrackingCode] = useState(`CG-BLR-MYS-${Math.floor(100 + Math.random() * 900)}`);
  const [productId, setProductId] = useState(4); // Default Vaccines / Insulin
  const [originName, setOriginName] = useState('Bengaluru Biotech Cold Vault');
  const [destName, setDestName] = useState('Mysuru District Medical Depot');
  const [vehicleId, setVehicleId] = useState(`KA-01-CG-${Math.floor(1000 + Math.random() * 9000)}`);
  const [reeferStatus, setReeferStatus] = useState('NORMAL');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const now = new Date();
      const eta = new Date(now.getTime() + 3 * 3600 * 1000);

      await endpoints.createShipment({
        tracking_code: trackingCode,
        product_id: productId,
        origin_name: originName,
        origin_lat: 12.9716,
        origin_lng: 77.5946,
        dest_name: destName,
        dest_lat: 12.2958,
        dest_lng: 76.6394,
        current_lat: 12.9716,
        current_lng: 77.5946,
        departure_time: now.toISOString(),
        eta: eta.toISOString(),
        status: 'IN_TRANSIT',
        initial_quality_score: 100.0,
        vehicle_id: vehicleId,
        reefer_status: reeferStatus,
      });

      onShipmentCreated();
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to deploy shipment.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-2xl border border-slate-400/20 bg-[#0F172A] p-6 text-slate-100 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-400/15 pb-4">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-400/30 text-cyan-400">
              <Truck className="h-4 w-4" />
            </div>
            <h3 className="font-bold text-sm text-white">Deploy New NH-275 Reefer Unit</h3>
          </div>
          <button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white">
            <X className="h-5 w-5" />
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-mono text-[10px] uppercase text-slate-400">Tracking Code</label>
              <input
                type="text"
                required
                value={trackingCode}
                onChange={(e) => setTrackingCode(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-400/20 bg-[#070B14] px-3 py-2 font-mono text-xs text-white focus:border-cyan-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block font-mono text-[10px] uppercase text-slate-400">Vehicle ID</label>
              <input
                type="text"
                required
                value={vehicleId}
                onChange={(e) => setVehicleId(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-400/20 bg-[#070B14] px-3 py-2 font-mono text-xs text-white focus:border-cyan-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase text-slate-400">Arrhenius Cargo Profile</label>
            <select
              value={productId}
              onChange={(e) => setProductId(Number(e.target.value))}
              className="mt-1 block w-full rounded-lg border border-slate-400/20 bg-[#070B14] px-3 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
            >
              <option value={1}>Fresh Strawberries (0.0°C – 4.0°C | Ea=55 kJ/mol)</option>
              <option value={2}>Alphonso Mangoes (10.0°C – 13.0°C | Ea=50 kJ/mol)</option>
              <option value={3}>Pasteurized Fresh Dairy (1.0°C – 4.0°C | Ea=58 kJ/mol)</option>
              <option value={4}>Vaccines / Insulin (2.0°C – 8.0°C | Ea=68 kJ/mol)</option>
              <option value={5}>mRNA / Ultra-Cold Biologics (-25°C – -15°C | Ea=85 kJ/mol)</option>
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-mono text-[10px] uppercase text-slate-400">Origin Hub</label>
              <input
                type="text"
                required
                value={originName}
                onChange={(e) => setOriginName(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-400/20 bg-[#070B14] px-3 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block font-mono text-[10px] uppercase text-slate-400">Destination Hub</label>
              <input
                type="text"
                required
                value={destName}
                onChange={(e) => setDestName(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-400/20 bg-[#070B14] px-3 py-2 text-xs text-white focus:border-cyan-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase text-slate-400">Initial Reefer State</label>
            <select
              value={reeferStatus}
              onChange={(e) => setReeferStatus(e.target.value)}
              className="mt-1 block w-full rounded-lg border border-slate-400/20 bg-[#070B14] px-3 py-2 font-mono text-xs text-white focus:border-cyan-500 focus:outline-none"
            >
              <option value="NORMAL">NORMAL (Optimal Chilling)</option>
              <option value="DEGRADED">DEGRADED (Progressive Thermal Drift)</option>
              <option value="CRITICAL">CRITICAL (High Excursion Risk)</option>
            </select>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-400/15">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-400/20 px-4 py-2 text-xs font-semibold text-slate-300 hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-cyan-600 px-4 py-2 font-mono text-xs font-bold text-white hover:bg-cyan-500 disabled:opacity-50"
            >
              {submitting ? 'DEPLOYING...' : 'DEPLOY UNIT'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
