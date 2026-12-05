import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 25000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Consistent JWT attachment using coldguard_token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('coldguard_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Graceful cold-start retry (Render/serverless spin-up) + 401 redirect handling
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const config = error.config as any;
    const status = error.response?.status;

    if (
      config &&
      !config._retriedColdStart &&
      (error.code === 'ECONNABORTED' || error.message?.includes('Network Error') || status === 502 || status === 503 || status === 504)
    ) {
      config._retriedColdStart = true;
      await new Promise((res) => setTimeout(res, 1500));
      return api(config);
    }

    if (status === 401 && !window.location.pathname.includes('/login')) {
      localStorage.removeItem('coldguard_token');
      localStorage.removeItem('coldguard_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const endpoints = {
  // Auth
  login: (data: { email: string; password: string }) => api.post('/auth/login', data),
  register: (data: any) => api.post('/auth/register', data),
  getMe: () => api.get('/auth/me'),

  // Dashboard & Corridor
  getKPIs: () => api.get('/dashboard/kpis'),
  getDpcbComparison: () => api.get('/dashboard/dpcb-comparison'),
  getCorridorRoute: () => api.get('/routing/corridor'),

  // ML Metrics & Dataset Upload
  getMlMetrics: () => api.get('/ml/metrics'),
  uploadDataset: (file: File, cargoProfile: string) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/data/upload?cargo_profile=${encodeURIComponent(cargoProfile)}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    });
  },

  // Facilities
  getFacilities: () => api.get('/facilities'),
  createFacility: (data: any) => api.post('/facilities', data),

  // Alerts & Incidents
  getAlerts: (params?: any) => api.get('/alerts', { params }),
  acknowledgeAlert: (alertId: number | string) => api.post(`/alerts/${alertId}/acknowledge`),
  getIncidents: () => api.get('/alerts/incidents'),
  resolveIncident: (incidentId: number | string, notes = 'Resolved via Control Room') =>
    api.post(`/alerts/incidents/${incidentId}/resolve?action_notes=${encodeURIComponent(notes)}`),

  // Shipments & Digital Twin
  getShipments: () => api.get('/shipments'),
  createShipment: (data: any) => api.post('/shipments', data),
  getShipmentDetail: (shipmentId: number | string) => api.get(`/shipments/${shipmentId}`),
  getDigitalTwin: (shipmentId: number | string) => api.get(`/shipments/${shipmentId}/digital-twin`),
  getShipmentReport: (shipmentId: number | string, format: 'json' | 'csv' = 'json') =>
    api.get(`/shipments/${shipmentId}/report?format=${format}`),
  runWhatIfKinetics: (payload: {
    shipment_id?: number;
    cargo_profile?: string;
    base_temp_c?: number;
    traffic_delay_mins: number;
    ambient_heat_spike_c: number;
    eco_cycling_enabled: boolean;
    pcm_reserve_engaged?: boolean;
  }) => api.post('/kinetics/what-if', payload),

  // Telemetry, Predictions & Dual-Mode Rescue
  getLatestTelemetry: (shipmentId: number | string) => api.get(`/telemetry/${shipmentId}/latest`),
  getTelemetryHistory: (shipmentId: number | string) => api.get(`/telemetry/${shipmentId}/history`),
  getSensorTrust: (shipmentId: number | string) => api.get(`/telemetry/${shipmentId}/trust`),
  getLatestPrediction: (shipmentId: number | string) => api.get(`/predictions/${shipmentId}/latest`),
  getRescueRecommendations: (statusFilter = 'PROPOSED') =>
    api.get(`/rescue/recommendations?status_filter=${statusFilter}`),
  getRescueOptions: (shipmentId: number | string) => api.get(`/rescue/${shipmentId}/options`),
  simulateStranded: (payload?: { shipment_id?: number; cabin_temp_c?: number }) =>
    api.post('/rescue/simulate-stranded', payload || {}),
  approveRescue: (recId: number | string) => api.post(`/rescue/${recId}/approve`),
  rejectRescue: (recId: number | string) => api.post(`/rescue/${recId}/reject`),

  // ESG & SLA Adjudication
  getEsgLedger: () => api.get('/esg/ledger'),

  // Simulator
  triggerSimulatorTick: () => api.post('/simulator/tick'),
  simulateThermalDrift: (trackingCode = 'CG-BLR-MYS-001') =>
    api.post('/simulator/drift', { tracking_code: trackingCode }),
  getSimulatorStatus: () => api.get('/simulator/status'),

  // Health
  getHealth: () => api.get('/health'),
};

export default api;
