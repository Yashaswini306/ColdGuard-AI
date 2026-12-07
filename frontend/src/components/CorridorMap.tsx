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
          </g></svg>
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
          </g></svg>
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
      <div style="position:relative;display:flex;flex-direction:column;align-items:center;transform:translate(-50%,-58%);">
        <div style="position:relative;width:58px;height:46px;display:flex;align-items:center;justify-content:center;">
          <span class="pro-radar-ring" style="position:absolute;inset:4px;border-radius:9999px;background:${color}22;border:1.5px solid ${color};"></span>
          <div class="cartoon-truck-body" style="position:relative;filter:drop-shadow(0 6px 8px rgba(15,23,42,0.55));">
            <svg width="56" height="44" viewBox="0 0 96 74" fill="none" xmlns="http://www.w3.org/2000/svg"><g transform="translate(96, 0) scale(-1, 1)">
              <!-- Ground Shadow -->
              <ellipse cx="48" cy="66" rx="38" ry="5" fill="rgba(15,23,42,0.4)"/>
              <!-- Rear & Front Far Wheels -->
              <ellipse cx="22" cy="56" rx="6" ry="7" fill="#0F172A"/>
              <ellipse cx="70" cy="58" rx="6" ry="7" fill="#0F172A"/>
              <!-- Orange Side Guard Rails (like reference truck) -->
              <rect x="44" y="47" width="28" height="7" rx="1.5" fill="#EA580C" stroke="#1E293B" stroke-width="1.5"/>
              <rect x="47" y="49" width="10" height="3" fill="#0F172A"/>
              <rect x="60" y="49" width="9" height="3" fill="#0F172A"/>
              <!-- Isometric White Refrigerated Cargo Box -->
              <!-- Top Roof of Box -->
              <polygon points="34,12 86,6 92,10 42,16" fill="#F1F5F9" stroke="#334155" stroke-width="1.8" stroke-linejoin="round"/>
              <!-- Side Panel of Box -->
              <polygon points="42,16 92,10 92,44 42,48" fill="#FFFFFF" stroke="#334155" stroke-width="2" stroke-linejoin="round"/>
              <!-- Subtle Panel Rib Lines -->
              <line x1="58" y1="14" x2="58" y2="46.5" stroke="#CBD5E1" stroke-width="1.3"/>
              <line x1="75" y1="12" x2="75" y2="45" stroke="#CBD5E1" stroke-width="1.3"/>
              <!-- Lower Aluminum Trim with Amber/Red Reflector Dots -->
              <polygon points="42,45 92,41 92,44 42,48" fill="#94A3B8"/>
              <circle cx="49" cy="46" r="1.2" fill="#F97316"/>
              <circle cx="62" cy="45" r="1.2" fill="#F97316"/>
              <circle cx="75" cy="44" r="1.2" fill="#F97316"/>
              <circle cx="87" cy="43" r="1.2" fill="#EF4444"/>
              <!-- Aerodynamic White Roof Fairing / Wind Deflector -->
              <path d="M14 23C17 15 26 13 38 13L42 22L14 23Z" fill="#F8FAFC" stroke="#334155" stroke-width="1.8" stroke-linejoin="round"/>
              <!-- Cab Body (Front & Side) -->
              <path d="M8 25C8 22 11 21 15 21H31L42 22V50L28 53H10C8 53 7 50 7 46L8 25Z" fill="#FFFFFF" stroke="#1E293B" stroke-width="2" stroke-linejoin="round"/>
              <!-- Large Front Windshield -->
              <polygon points="10,24 28,24 27,36 9,36" fill="#93C5FD" stroke="#1E293B" stroke-width="1.8" stroke-linejoin="round"/>
              <!-- Windshield Reflection & Wipers -->
              <polygon points="12,26 19,26 15,34 11,34" fill="#E0F2FE" opacity="0.75"/>
              <line x1="12" y1="35" x2="18" y2="33" stroke="#0F172A" stroke-width="1.4" stroke-linecap="round"/>
              <line x1="20" y1="35" x2="26" y2="33" stroke="#0F172A" stroke-width="1.4" stroke-linecap="round"/>
              <!-- Side Cab Window -->
              <polygon points="31,24 40,25 40,36 31,37" fill="#64748B" stroke="#1E293B" stroke-width="1.6" stroke-linejoin="round"/>
              <!-- Side Mirrors -->
              <rect x="4" y="26" width="3" height="7" rx="1" fill="#0F172A"/>
              <rect x="29" y="26" width="3" height="8" rx="1" fill="#0F172A"/>
              <!-- Front Black Grille -->
              <rect x="11" y="39" width="14" height="6" rx="1.5" fill="#1E293B"/>
              <line x1="12" y1="41" x2="24" y2="41" stroke="#475569" stroke-width="1"/>
              <line x1="12" y1="43" x2="24" y2="43" stroke="#475569" stroke-width="1"/>
              <!-- Headlights with Amber Turn Signals -->
              <polygon points="7,39 10,39 10,45 7,44" fill="#FDE047" stroke="#1E293B" stroke-width="1.2"/>
              <polygon points="26,39 29,39 29,44 26,45" fill="#FB923C" stroke="#1E293B" stroke-width="1.2"/>
              <!-- Heavy Black Front Bumper -->
              <path d="M6 46H29L30 52H7L6 46Z" fill="#1E293B" stroke="#0F172A" stroke-width="1.5"/>
              <rect x="14" y="48" width="7" height="2.5" rx="0.5" fill="#CBD5E1"/>
              <!-- Black Wheel Arches & Detailed Alloy Wheels -->
              <path d="M30 53C30 45 43 45 43 53" stroke="#0F172A" stroke-width="3.5" stroke-linecap="round"/>
              <circle cx="36.5" cy="55" r="7.5" fill="#1E293B" stroke="#0F172A" stroke-width="2"/>
              <circle cx="36.5" cy="55" r="3.5" fill="#CBD5E1"/>
              <circle cx="36.5" cy="55" r="1.5" fill="#334155"/>
              <circle cx="78" cy="51" r="7.5" fill="#1E293B" stroke="#0F172A" stroke-width="2"/>
              <circle cx="78" cy="51" r="3.5" fill="#CBD5E1"/>
              <circle cx="78" cy="51" r="1.5" fill="#334155"/>
            </g></svg>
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
          <Polyline positions={mainPolyline} color="#0f172a" weight={8} opacity={0.85}  dashArray="8, 12" className="zepto-marching-dots" />
          <Polyline positions={mainPolyline} color="#0284c7" weight={5} opacity={0.9}  dashArray="8, 12" className="zepto-marching-dots" />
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
