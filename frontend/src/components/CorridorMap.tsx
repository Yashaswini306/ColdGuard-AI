import React from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline } from 'react-leaflet';
import L from 'leaflet';
import { ColdStorageFacility } from '../types';
import { Link } from 'react-router-dom';
import { Building2, Phone } from 'lucide-react';

delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

const createTruckPin = (color: string, label: string, isCritical: boolean) => {
  return L.divIcon({
    className: 'custom-div-icon',
    html: `
      <div class="${isCritical ? 'marker-pulse-critical' : ''}" style="background-color: ${color}; width: 30px; height: 30px; border-radius: 50%; border: 2px solid #0F172A; box-shadow: 0 0 12px ${color}88; display: flex; align-items: center; justify-content: center; color: white; font-family: monospace; font-weight: 800; font-size: 10px;">
        ${label}
      </div>
    `,
    iconSize: [30, 30],
    iconAnchor: [15, 15],
    popupAnchor: [0, -15],
  });
};

const createFacilityPin = () => {
  return L.divIcon({
    className: 'custom-div-icon',
    html: `
      <div style="background-color: #0F172A; width: 24px; height: 24px; border-radius: 6px; border: 1.5px solid #38BDF8; box-shadow: 0 0 8px rgba(56,189,248,0.4); display: flex; align-items: center; justify-content: center; color: #38BDF8; font-family: monospace; font-weight: 700; font-size: 10px;">
        H
      </div>
    `,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    popupAnchor: [0, -12],
  });
};

interface DiversionRoute {
  shipment_id: number;
  tracking_code: string;
  target_name: string;
  distance_km: number;
  duration_minutes: number;
  coordinates: [number, number][];
  source: string;
}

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
    remaining_safe_thermal_budget_mins?: number;
    current_lat: number;
    current_lng: number;
  }>;
  facilities: ColdStorageFacility[];
  corridorPolyline?: [number, number][];
  diversionRoutes?: DiversionRoute[];
}

const FALLBACK_NH275: [number, number][] = [
  [12.9716, 77.5946],
  [12.8980, 77.4820],
  [12.8016, 77.3828],
  [12.7209, 77.2799],
  [12.6518, 77.2089],
  [12.5844, 77.0450],
  [12.5218, 76.8951],
  [12.4181, 76.6947],
  [12.2958, 76.6394],
];

export const CorridorMap: React.FC<CorridorMapProps> = ({
  shipments,
  facilities,
  corridorPolyline,
  diversionRoutes = [],
}) => {
  const center: [number, number] = [12.635, 77.117];
  const mainPolyline = corridorPolyline && corridorPolyline.length > 1 ? corridorPolyline : FALLBACK_NH275;

  return (
    <div className="relative h-full w-full overflow-hidden rounded-xl border border-slate-400/15 bg-[#070B14]">
      <MapContainer center={center} zoom={9} scrollWheelZoom={true} style={{ height: '100%', width: '100%' }}>
        {/* Dark CartoDB Matter Basemap for Industrial Control Room */}
        <TileLayer
          attribution='&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Primary OSRM NH-275 Expressway Polyline */}
        <Polyline positions={mainPolyline} color="#38BDF8" weight={4} opacity={0.75} />

        {/* Active OSRM Diversion Routes for At-Risk Trucks */}
        {diversionRoutes.map((dr) => (
          <Polyline
            key={`divert-${dr.shipment_id}`}
            positions={dr.coordinates}
            color="#F43F5E"
            weight={4}
            opacity={0.9}
            dashArray="6, 6"
          />
        ))}

        {/* Cold Storage Hubs */}
        {facilities.map((fac) => (
          <Marker key={`fac-${fac.id}`} position={[fac.lat, fac.lng]} icon={createFacilityPin()}>
            <Popup>
              <div className="space-y-1.5 text-xs">
                <div className="flex items-center gap-1.5 font-bold text-cyan-300">
                  <Building2 className="h-3.5 w-3.5" />
                  <span>{fac.name}</span>
                </div>
                <div className="text-slate-400">{fac.city}, Karnataka &bull; Cold Hub</div>
                <div className="rounded bg-slate-800/90 border border-slate-700 p-2 font-mono text-[11px]">
                  <div>OPEN CAPACITY: <span className="text-emerald-400 font-bold">{fac.available_capacity_tons} TONS</span></div>
                  <div>RANGE: {fac.min_temp}°C to {fac.max_temp}°C</div>
                </div>
                <div className="flex items-center gap-1 text-[11px] text-slate-400">
                  <Phone className="h-3 w-3" />
                  <span>{fac.contact_phone}</span>
                </div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Pulsing Risk-Coded Trucks */}
        {shipments.map((s) => {
          const isCritical =
            s.risk_level === 'CRITICAL' || s.reefer_status === 'FAILED' || s.current_temp > s.product_max_temp;
          const isWarning = !isCritical && (s.risk_level === 'HIGH' || s.risk_level === 'MEDIUM');
          const pinColor = isCritical ? '#F43F5E' : isWarning ? '#F59E0B' : s.status === 'REROUTED' ? '#38BDF8' : '#10B981';
          const label = isCritical ? 'CRIT' : isWarning ? 'WARN' : s.status === 'REROUTED' ? 'RERT' : 'OK';

          return (
            <Marker
              key={`ship-${s.id}`}
              position={[s.current_lat, s.current_lng]}
              icon={createTruckPin(pinColor, label, isCritical)}
            >
              <Popup>
                <div className="space-y-2 text-xs min-w-[210px]">
                  <div className="flex items-center justify-between border-b border-slate-700 pb-1.5">
                    <span className="font-mono font-bold text-slate-100">{s.tracking_code}</span>
                    <span
                      className="rounded px-1.5 py-0.5 font-mono text-[10px] font-bold text-white"
                      style={{ backgroundColor: pinColor }}
                    >
                      {s.risk_level}
                    </span>
                  </div>
                  <div className="text-slate-300 font-medium">{s.product_name}</div>
                  <div className="grid grid-cols-2 gap-1.5 font-mono text-[11px] bg-slate-800/80 p-2 rounded border border-slate-700">
                    <div>
                      <div className="text-[9px] text-slate-400">CABIN</div>
                      <div className={s.current_temp > s.product_max_temp ? 'text-rose-400 font-bold' : 'text-emerald-400 font-bold'}>
                        {s.current_temp.toFixed(1)}°C
                      </div>
                    </div>
                    <div>
                      <div className="text-[9px] text-slate-400">30M PRED</div>
                      <div className="text-cyan-300 font-bold">{s.predicted_temp_30m.toFixed(1)}°C</div>
                    </div>
                    <div>
                      <div className="text-[9px] text-slate-400">BREACH RISK</div>
                      <div className="text-amber-300 font-bold">{(s.excursion_probability * 100).toFixed(0)}%</div>
                    </div>
                    <div>
                      <div className="text-[9px] text-slate-400">BUDGET</div>
                      <div className="text-slate-200 font-bold">{s.remaining_safe_thermal_budget_mins ?? '--'}m</div>
                    </div>
                  </div>
                  <div className="flex gap-1.5 pt-1">
                    <Link
                      to={`/shipments?id=${s.id}`}
                      className="flex-1 text-center rounded bg-cyan-600 px-2 py-1 font-semibold text-[11px] text-white hover:bg-cyan-500 transition"
                    >
                      Digital Twin
                    </Link>
                    <Link
                      to="/rescue"
                      className="flex-1 text-center rounded bg-rose-600 px-2 py-1 font-semibold text-[11px] text-white hover:bg-rose-500 transition"
                    >
                      Rescue Center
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
