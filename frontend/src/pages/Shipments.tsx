import React, { useEffect, useState } from 'react';
import { endpoints } from '../api';
import { Shipment } from '../types';
import { Link } from 'react-router-dom';
import { CreateShipmentModal } from '../components/CreateShipmentModal';
import {
  Truck,
  Plus,
  Search,
  Filter,
  ArrowUpRight,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  RotateCcw
} from 'lucide-react';

export const Shipments: React.FC = () => {
  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [productFilter, setProductFilter] = useState<string>('ALL');
  const [isModalOpen, setIsModalOpen] = useState(false);

  const fetchShipments = async () => {
    try {
      const res = await endpoints.getShipments();
      setShipments(res.data);
    } catch (err) {
      console.error('Failed to load shipments', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchShipments();
  }, []);

  const filteredShipments = shipments.filter((s) => {
    const matchesSearch =
      s.tracking_code.toLowerCase().includes(searchTerm.toLowerCase()) ||
      s.vehicle_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      s.product?.name.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesStatus = statusFilter === 'ALL' || s.status === statusFilter;
    const matchesProduct = productFilter === 'ALL' || s.product?.name.includes(productFilter);

    return matchesSearch && matchesStatus && matchesProduct;
  });

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900">
            Expressway Shipments Manifest
          </h1>
          <p className="text-xs text-slate-500">
            Corridor cargo tracking with real-time telemetry, Arrhenius degradation, and rescue options.
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-blue-700 transition"
        >
          <Plus className="h-4 w-4" />
          <span>Deploy New Shipment</span>
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row gap-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm">
        <div className="relative flex-1">
          <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-400">
            <Search className="h-4 w-4" />
          </div>
          <input
            type="text"
            placeholder="Search by tracking code, vehicle, or cargo..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="block w-full rounded-lg border border-slate-200 bg-slate-50/50 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>

        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5 text-xs text-slate-500 font-medium">
            <Filter className="h-3.5 w-3.5" />
            <span>Status:</span>
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white py-1.5 px-2.5 text-xs text-slate-700 focus:border-blue-500 focus:outline-none"
          >
            <option value="ALL">All Statuses</option>
            <option value="IN_TRANSIT">In Transit</option>
            <option value="REROUTED">Rerouted</option>
            <option value="DELIVERED">Delivered</option>
          </select>

          <select
            value={productFilter}
            onChange={(e) => setProductFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white py-1.5 px-2.5 text-xs text-slate-700 focus:border-blue-500 focus:outline-none"
          >
            <option value="ALL">All Products</option>
            <option value="Strawberries">Strawberries</option>
            <option value="Mangoes">Mangoes</option>
            <option value="Dairy">Fresh Dairy</option>
          </select>
        </div>
      </div>

      {/* Manifest Table */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        {loading ? (
          <div className="flex h-64 items-center justify-center text-xs text-slate-400">
            Loading shipments...
          </div>
        ) : filteredShipments.length === 0 ? (
          <div className="flex h-64 flex-col items-center justify-center text-xs text-slate-400">
            <Truck className="h-8 w-8 text-slate-300 mb-2" />
            No shipments match the selected criteria.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-6">Tracking Code</th>
                  <th className="py-3 px-4">Cargo Profile</th>
                  <th className="py-3 px-4">Vehicle</th>
                  <th className="py-3 px-4">Route</th>
                  <th className="py-3 px-4">Reefer Health</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">ETA</th>
                  <th className="py-3 px-6 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredShipments.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3.5 px-6 font-bold text-slate-900">
                      <Link to={`/shipments/${s.id}`} className="hover:text-blue-600 transition">
                        {s.tracking_code}
                      </Link>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="font-semibold text-slate-800">{s.product?.name}</div>
                      <div className="text-[11px] text-slate-500">
                        Safe: {s.product?.min_temp}°C &ndash; {s.product?.max_temp}°C
                      </div>
                    </td>
                    <td className="py-3.5 px-4 font-medium text-slate-700">
                      {s.vehicle_id}
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="text-slate-800">{s.origin_name}</div>
                      <div className="text-[11px] text-slate-400">&rarr; {s.dest_name}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          s.reefer_status === 'CRITICAL'
                            ? 'bg-rose-100 text-rose-700'
                            : s.reefer_status === 'DEGRADED'
                            ? 'bg-amber-100 text-amber-700'
                            : 'bg-emerald-100 text-emerald-700'
                        }`}
                      >
                        {s.reefer_status}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                          s.status === 'REROUTED'
                            ? 'bg-blue-100 text-blue-700'
                            : s.status === 'IN_TRANSIT'
                            ? 'bg-slate-100 text-slate-700'
                            : 'bg-emerald-100 text-emerald-700'
                        }`}
                      >
                        {s.status}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-slate-500">
                      {new Date(s.eta).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </td>
                    <td className="py-3.5 px-6 text-right">
                      <Link
                        to={`/shipments/${s.id}`}
                        className="inline-flex items-center gap-1 rounded bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-blue-700 hover:bg-blue-600 hover:text-white transition"
                      >
                        <span>Telemetry & Rescue</span>
                        <ArrowUpRight className="h-3 w-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Deployment Modal */}
      <CreateShipmentModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onShipmentCreated={fetchShipments}
      />
    </div>
  );
};
