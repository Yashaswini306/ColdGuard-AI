import React, { useState, useEffect } from 'react';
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
  const ringColor = isCritical ? 'rgba(244,63,94,0.45)' : 'rgba(16,185,129,0.4)';
  return L.divIcon({
    className: 'custom-div-icon smooth-truck-marker',
    html: `
      <div style="position:relative;width:38px;height:38px;display:flex;align-items:center;justify-content:center;">
        <span style="position:absolute;inset:0;border-radius:9999px;background:${ringColor};animation:ping 1.8s cubic-bezier(0,0,0.2,1) infinite;"></span>
        <div style="position:relative;background:#0f172a;border:2.5px solid ${color};color:#fff;width:32px;height:32px;border-radius:9999px;display:flex;flex-direction:column;align-items:center;justify-content:center;box-shadow:0 4px 12px rgba(0,0,0,0.6);">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/>
            <path d="M15 18H9"/>
            <path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/>
            <circle cx="17" cy="18" r="2"/>
            <circle cx="7" cy="18" r="2"/>
          </svg>
        </div>
        <span style="position:absolute;bottom:-13px;background:#0f172a;border:1px solid ${color};color:#f8fafc;font-size:9px;font-weight:700;padding:0px 4px;border-radius:4px;white-space:nowrap;">${label}</span>
      </div>
    `,
    iconSize: [38, 38],
    iconAnchor: [19, 19],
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

const createTruckIcon = (color: string, statusText: string) =>
  L.divIcon({
    className: 'custom-div-icon moving-truck-icon',
    html: `
      <div style="position:relative;width:42px;height:42px;display:flex;align-items:center;justify-content:center;">
        <span style="position:absolute;inset:2px;border-radius:9999px;background:${color};opacity:0.28;animation:ping 1.6s cubic-bezier(0,0,0.2,1) infinite;"></span>
        <div class="truck-svg-bob" style="position:relative;background:#0f172a;border:2.5px solid ${color};width:34px;height:34px;border-radius:9999px;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 12px rgba(0,0,0,0.65);">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/>
            <path d="M15 18H9"/>
            <path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/>
            <circle cx="17" cy="18" r="2"/>
            <circle cx="7" cy="18" r="2"/>
          </svg>
        </div>
        <span style="position:absolute;bottom:-12px;background:#0f172a;border:1px solid ${color};color:#fff;font-size:8.5px;font-weight:800;padding:0 4px;border-radius:4px;letter-spacing:0.3px;">${statusText}</span>
      </div>
    `,
    iconSize: [42, 42],
    iconAnchor: [21, 21],
  });

const createHubIcon = () =>
  L.divIcon({
    className: 'custom-div-icon',
    html: `<div style="background:#0284c7;border:2px solid #e0f2fe;color:#fff;font-size:9px;font-weight:800;padding:2px 5px;border-radius:6px;box-shadow:0 2px 8px rgba(0,0,0,0.5);">HUB</div>`,
    iconSize: [32, 20],
    iconAnchor: [16, 10],
  });


const createProTruckIcon = (color: string, shortId: string, statusLabel: string) =>
  L.divIcon({
    className: 'custom-div-icon pro-truck-marker',
    html: `
      <div style="position:relative;display:flex;flex-direction:column;align-items:center;transform:translate(-50%,-55%);">
        <div style="position:relative;width:48px;height:48px;display:flex;align-items:center;justify-content:center;">
          <span class="pro-radar-ring" style="position:absolute;inset:2px;border-radius:9999px;background:${color}33;border:2px solid ${color};"></span>
          <div class="cartoon-truck-body" style="position:relative;filter:drop-shadow(0 5px 8px rgba(0,0,0,0.55));">
            <svg width="44" height="36" viewBox="0 0 64 48" fill="none" xmlns="http://www.w3.org/2000/svg">
              <!-- Ground Shadow -->
              <ellipse cx="32" cy="44" rx="24" ry="3.5" fill="rgba(15,23,42,0.45)"/>
              <!-- Cold Cargo Box -->
              <rect x="4" y="10" width="34" height="24" rx="5" fill="#F8FAFC" stroke="#0F172A" stroke-width="3"/>
              <!-- Cooling Stripe on Cargo Box -->
              <rect x="6" y="18" width="30" height="6" fill="${color}"/>
              <!-- Snowflake / Cold Emblem -->
              <circle cx="21" cy="21" r="4" fill="#FFFFFF"/>
              <!-- Truck Cab -->
              <path d="M38 16H49C52.5 16 55 18.5 56 22L58 28C58.6 29.5 58 34 55 34H38V16Z" fill="${color}" stroke="#0F172A" stroke-width="3" stroke-linejoin="round"/>
              <!-- Windshield Window -->
              <path d="M42 19H48.5C50.2 19 51.5 20.2 52 22L53 25H42V19Z" fill="#BAE6FD" stroke="#0F172A" stroke-width="2" stroke-linejoin="round"/>
              <!-- Headlight -->
              <rect x="55" y="27" width="4" height="4" rx="1.5" fill="#FACC15" stroke="#0F172A" stroke-width="1.5"/>
              <!-- Bumper -->
              <rect x="3" y="32" width="56" height="4" rx="2" fill="#334155" stroke="#0F172A" stroke-width="2"/>
              <!-- Rear Cartoon Wheel -->
              <circle cx="17" cy="36" r="6.5" fill="#1E293B" stroke="#0F172A" stroke-width="3"/>
              <circle cx="17" cy="36" r="2.5" fill="#E2E8F0"/>
              <!-- Front Cartoon Wheel -->
              <circle cx="47" cy="36" r="6.5" fill="#1E293B" stroke="#0F172A" stroke-width="3"/>
              <circle cx="47" cy="36" r="2.5" fill="#E2E8F0"/>
            </svg>
          </div>
        </div>
        <div style="margin-top:-2px;display:flex;align-items:center;gap:4px;background:rgba(15,23,42,0.95);border:1.5px solid ${color};padding:1px 7px;border-radius:9999px;box-shadow:0 3px 8px rgba(0,0,0,0.55);white-space:nowrap;">
          <span style="width:6px;height:6px;border-radius:9999px;background:${color};display:inline-block;"></span>
          <span style="color:#ffffff;font-size:9.5px;font-weight:800;">#${shortId}</span>
          <span style="color:${color};font-size:8.5px;font-weight:900;">${statusLabel}</span>
        </div>
      </div>
    `,
    iconSize: [0, 0],
    iconAnchor: [0, 0],
  });

const createProHubIcon = () =>
  L.divIcon({
    className: 'custom-div-icon',
    html: `<div style="transform:translate(-50%,-50%);display:flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:9999px;background:rgba(15,23,42,0.9);border:1.5px solid #38bdf8;box-shadow:0 2px 8px rgba(0,0,0,0.45);" title="Cold Storage Hub"><div style="width:7px;height:7px;border-radius:9999px;background:#38bdf8;"></div></div>`,
    iconSize: [0, 0],
    iconAnchor: [0, 0],
  });

export const CorridorMap: React.FC<CorridorMapProps> = ({
  shipments,
  facilities,
  corridorPolyline,
  diversionRoutes = [],
}) => {
  const center: [number, number] = [12.635, 77.117];
  const mainPolyline = corridorPolyline && corridorPolyline.length > 1 ? corridorPolyline : FALLBACK_NH275;

  const [glideTick, setGlideTick] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setGlideTick((t) => t + 1), 1000);
    return () => clearInterval(id);
  }, []);

  const [tickStep, setTickStep] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setTickStep((t) => t + 1), 900);
    return () => clearInterval(id);
  }, []);

  const [glideStep, setGlideStep] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => {
      setGlideStep((prev) => (prev + 1) % 100);
    }, 1200);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="relative h-full w-full overflow-hidden rounded-xl border border-slate-400/15 bg-[#070B14]">
      <MapContainer center={center} zoom={9} scrollWheelZoom={true} style={{ height: '100%', width: '100%' }}>
        {/* Dark CartoDB Matter Basemap for Industrial Control Room */}
        <TileLayer
          attribution='&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Primary OSRM NH-275 Expressway Polyline */}
        <>
          <>
          <>
          <Polyline positions={mainPolyline} color="#0f172a" weight={8} opacity={0.85} />
          <Polyline positions={mainPolyline} color="#0284c7" weight={5} opacity={0.9} />
          <Polyline
            positions={mainPolyline}
            color="#ffffff"
            weight={3}
            opacity={0.95}
            dashArray="6, 12"
            className="zepto-marching-dots"
          />
        </>
          <Polyline positions={mainPolyline} color="#38bdf8" weight={3.5} opacity={0.95} dashArray="8, 10" className="zepto-dotted-route" />
        </>
          <Polyline
            positions={mainPolyline}
            color="#38bdf8"
            weight={3.5}
            opacity={0.95}
            dashArray="8, 10"
            className="live-delivery-dotted-route"
          />
        </>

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
              position={(() => {
            if (!mainPolyline || mainPolyline.length < 2) return [s.current_lat, s.current_lng];
            const baseIdx = mainPolyline.reduce((best, pt, idx) => {
              const d = Math.hypot(pt[0] - s.current_lat, pt[1] - s.current_lng);
              return d < best.d ? { idx, d } : best;
            }, { idx: 0, d: 999 }).idx;
            const offset = Math.floor((glideStep + (s.id || 1) * 3) / 4) % Math.max(1, mainPolyline.length - 1);
            const targetIdx = Math.min(mainPolyline.length - 1, (baseIdx + offset) % mainPolyline.length);
            const p1 = mainPolyline[targetIdx];
            const p2 = mainPolyline[Math.min(mainPolyline.length - 1, targetIdx + 1)];
            const frac = ((glideStep % 4) / 4);
            return [p1[0] + (p2[0] - p1[0]) * frac, p1[1] + (p2[1] - p1[1]) * frac];
          })()}
              icon={createProTruckIcon(pinColor, (s.tracking_code || 'TRK').slice(-3), s.risk_level === 'CRITICAL' ? 'ALERT' : s.risk_level === 'HIGH' ? 'WARM' : 'SAFE')}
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
