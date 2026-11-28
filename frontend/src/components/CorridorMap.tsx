import React, { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline } from 'react-leaflet';
import L from 'leaflet';
import { ColdStorageFacility } from '../types';
import { Link } from 'react-router-dom';
import { ShieldAlert, CheckCircle2, AlertTriangle, Building2, Phone } from 'lucide-react';

// Fix default leaflet icons path
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

// Custom colored SVG markers
const createCustomPin = (color: string, label: string) => {
  return L.divIcon({
    className: 'custom-div-icon',
    html: `
      <div style="background-color: ${color}; width: 28px; height: 28px; border-radius: 50%; border: 3px solid white; box-shadow: 0 4px 6px rgba(0,0,0,0.3); display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; font-size: 11px;">
        ${label}
      </div>
    `,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
    popupAnchor: [0, -14],
  });
};

const createFacilityPin = () => {
  return L.divIcon({
    className: 'custom-div-icon',
    html: `
      <div style="background-color: #0F172A; width: 24px; height: 24px; border-radius: 6px; border: 2px solid #94A3B8; box-shadow: 0 2px 4px rgba(0,0,0,0.25); display: flex; align-items: center; justify-content: center; color: #38BDF8; font-size: 12px;">
        🏛️
      </div>
    `,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    popupAnchor: [0, -12],
  });
};

interface CorridorMapProps {
  shipments: Array<{
    id: number;
    tracking_code: string;
    product_name: string;
    vehicle_id: string;
    status: string;
    reefer_status: string;
    current_temp: number;
    product_min_temp: number;
    product_max_temp: number;
    predicted_temp_30m: number;
    excursion_probability: number;
    risk_level: string;
    current_lat: number;
    current_lng: number;
  }>;
  facilities: ColdStorageFacility[];
  selectedShipmentId?: number;
}

// Bengaluru -> Bidadi -> Ramanagara -> Maddur -> Mandya -> Mysuru route coordinates
const HIGHWAY_ROUTE: [number, number][] = [
  [12.9716, 77.5946], // Bengaluru
  [12.8980, 77.4820], // Kengeri
  [12.8016, 77.3828], // Bidadi
  [12.7209, 77.2799], // Ramanagara
  [12.6518, 77.2089], // Channapatna
  [12.5844, 77.0450], // Maddur
  [12.5218, 76.8951], // Mandya
  [12.4181, 76.6947], // Srirangapatna
  [12.2958, 76.6394], // Mysuru
];

export const CorridorMap: React.FC<CorridorMapProps> = ({
  shipments,
  facilities,
  selectedShipmentId
}) => {
  const center: [number, number] = [12.6350, 77.1170]; // Midpoint of expressway near Channapatna

  return (
    <div className="relative h-full w-full overflow-hidden rounded-xl border border-slate-200 shadow-sm bg-slate-50">
      <MapContainer
        center={center}
        zoom={9}
        scrollWheelZoom={true}
        style={{ height: '100%', width: '100%' }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Bengaluru-Mysuru Expressway Polyline */}
        <Polyline
          positions={HIGHWAY_ROUTE}
          color="#3B82F6"
          weight={5}
          opacity={0.65}
          dashArray="8, 6"
        />

        {/* Cold Storage Facilities */}
        {facilities.map((fac) => (
          <Marker
            key={`fac-${fac.id}`}
            position={[fac.lat, fac.lng]}
            icon={createFacilityPin()}
          >
            <Popup>
              <div className="space-y-1 text-xs">
                <div className="flex items-center gap-1.5 font-bold text-slate-900">
                  <Building2 className="h-3.5 w-3.5 text-blue-600" />
                  <span>{fac.name}</span>
                </div>
                <div className="text-slate-500">{fac.city}, Karnataka &bull; Corridor Depot</div>
                <div className="rounded bg-slate-100 p-1.5 text-[11px] font-medium text-slate-700 mt-1">
                  <div>Capacity: <span className="font-bold text-emerald-700">{fac.available_capacity_tons} Tons Available</span></div>
                  <div>Temp Range: {fac.min_temp}°C to {fac.max_temp}°C</div>
                </div>
                <div className="flex items-center gap-1 text-[11px] text-slate-600 pt-1">
                  <Phone className="h-3 w-3 text-slate-400" />
                  <span>{fac.contact_phone}</span>
                </div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Live Shipments */}
        {shipments.map((s) => {
          let pinColor = '#10B981'; // Emerald Safe
          let label = 'OK';
          if (s.risk_level === 'CRITICAL' || s.current_temp > s.product_max_temp) {
            pinColor = '#EF4444'; // Rose
            label = '!!';
          } else if (s.risk_level === 'HIGH' || s.risk_level === 'MEDIUM') {
            pinColor = '#F59E0B'; // Amber
            label = '!';
          } else if (s.status === 'REROUTED') {
            pinColor = '#2563EB'; // Blue
            label = 'R';
          }

          return (
            <Marker
              key={`shipment-${s.id}`}
              position={[s.current_lat, s.current_lng]}
              icon={createCustomPin(pinColor, label)}
            >
              <Popup>
                <div className="space-y-1.5 text-xs">
                  <div className="flex items-center justify-between gap-3 border-b border-slate-100 pb-1">
                    <span className="font-bold text-slate-900">{s.tracking_code}</span>
                    <span
                      className="rounded px-1.5 py-0.5 text-[10px] font-bold text-white"
                      style={{ backgroundColor: pinColor }}
                    >
                      {s.risk_level}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500">Cargo:</span>{' '}
                    <span className="font-semibold text-slate-800">{s.product_name}</span>
                  </div>
                  <div>
                    <span className="text-slate-500">Reefer Temp:</span>{' '}
                    <span className={`font-bold ${s.current_temp > s.product_max_temp ? 'text-rose-600' : 'text-slate-900'}`}>
                      {s.current_temp.toFixed(1)}°C
                    </span>{' '}
                    <span className="text-[10px] text-slate-400">(Safe: {s.product_min_temp}–{s.product_max_temp}°C)</span>
                  </div>
                  <div className="rounded bg-slate-50 p-1.5 text-[11px]">
                    <div className="text-slate-600">
                      Pred. 30m: <span className="font-semibold">{s.predicted_temp_30m.toFixed(1)}°C</span>
                    </div>
                    <div className="text-slate-600">
                      Excursion Risk: <span className="font-semibold">{(s.excursion_probability * 100).toFixed(0)}%</span>
                    </div>
                  </div>
                  <div className="pt-1">
                    <Link
                      to={`/shipments/${s.id}`}
                      className="block text-center rounded bg-blue-600 px-2 py-1 text-[11px] font-semibold text-white hover:bg-blue-700 transition"
                    >
                      Open Live Telemetry & Rescue
                    </Link>
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
};
