import React, { useState } from 'react';
import { endpoints } from '../api';
import { X, Truck, Calendar, MapPin, Package } from 'lucide-react';

interface CreateShipmentModalProps {
  isOpen: boolean;
  onClose: () => void;
  onShipmentCreated: () => void;
}

export const CreateShipmentModal: React.FC<CreateShipmentModalProps> = ({
  isOpen,
  onClose,
  onShipmentCreated
}) => {
  const [trackingCode, setTrackingCode] = useState(`CG-BLR-MYS-${Math.floor(100 + Math.random() * 900)}`);
  const [productId, setProductId] = useState(1); // 1: Strawberries, 2: Mangoes, 3: Dairy
  const [originName, setOriginName] = useState('Bengaluru Distribution Hub');
  const [destName, setDestName] = useState('Mysuru Supermarket Hub');
  const [vehicleId, setVehicleId] = useState(`KA-01-EF-${Math.floor(1000 + Math.random() * 9000)}`);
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
      const eta = new Date(now.getTime() + 3 * 3600 * 1000); // 3 hours later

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
        reefer_status: reeferStatus
      });

      onShipmentCreated();
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create shipment.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl border border-slate-200">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-100 text-blue-600">
              <Truck className="h-4 w-4" />
            </div>
            <h3 className="font-bold text-base text-slate-900">Deploy New Corridor Shipment</h3>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 transition"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg bg-rose-50 p-3 text-xs text-rose-700 border border-rose-200">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Tracking Code</label>
              <input
                type="text"
                required
                value={trackingCode}
                onChange={(e) => setTrackingCode(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Vehicle ID</label>
              <input
                type="text"
                required
                value={vehicleId}
                onChange={(e) => setVehicleId(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">Perishable Cargo Type</label>
            <select
              value={productId}
              onChange={(e) => setProductId(Number(e.target.value))}
              className="mt-1 block w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value={1}>Fresh Strawberries (0.0°C – 4.0°C | Q10 = 2.2)</option>
              <option value={2}>Alphonso Mangoes (10.0°C – 13.0°C | Q10 = 2.0)</option>
              <option value={3}>Pasteurized Fresh Dairy (1.0°C – 4.0°C | Q10 = 2.5)</option>
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Corridor Origin</label>
              <input
                type="text"
                required
                value={originName}
                onChange={(e) => setOriginName(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Corridor Destination</label>
              <input
                type="text"
                required
                value={destName}
                onChange={(e) => setDestName(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">Initial Reefer Compressor Condition</label>
            <select
              value={reeferStatus}
              onChange={(e) => setReeferStatus(e.target.value)}
              className="mt-1 block w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value="NORMAL">NORMAL (Optimal chilling)</option>
              <option value="DEGRADED">DEGRADED (Simulate gradual insulation/coolant leak)</option>
              <option value="CRITICAL">CRITICAL (Stalled compressor)</option>
            </select>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-60 transition shadow-sm"
            >
              {submitting ? 'Deploying...' : 'Deploy Shipment'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
