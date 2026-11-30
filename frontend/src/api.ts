import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('coldguard_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const endpoints = {
  // Auth
  login: (data: { email: string; password: string }) => api.post('/auth/login', data),
  register: (data: any) => api.post('/auth/register', data),
  getMe: () => api.get('/auth/me'),

  // Dashboard
  getKPIs: () => api.get('/dashboard/kpis'),
  getDpcbComparison: () => api.get('/dashboard/dpcb-comparison'),

  // Facilities
  getFacilities: () => api.get('/facilities'),
  createFacility: (data: any) => api.post('/facilities', data),

  // Alerts & Incidents
  getAlerts: (params?: any) => api.get('/alerts', { params }),
  acknowledgeAlert: (alertId: number | string) => api.post(`/alerts/${alertId}/acknowledge`),
  getIncidents: () => api.get('/alerts/incidents'),
  resolveIncident: (incidentId: number | string) => api.post(`/alerts/incidents/${incidentId}/resolve`),

  // Shipments
  getShipments: () => api.get('/shipments'),
  createShipment: (data: any) => api.post('/shipments', data),
  getShipmentDetail: (shipmentId: number | string) => api.get(`/shipments/${shipmentId}`),
  getShipmentReport: (shipmentId: number | string) => api.get(`/shipments/${shipmentId}/report`),

  // Telemetry, Predictions & Rescue
  getLatestTelemetry: (shipmentId: number | string) => api.get(`/telemetry/${shipmentId}/latest`),
  getTelemetryHistory: (shipmentId: number | string) => api.get(`/telemetry/${shipmentId}/history`),
  getSensorTrust: (shipmentId: number | string) => api.get(`/telemetry/${shipmentId}/trust`),
  ingestTelemetry: (data: any) => api.post('/telemetry/ingest', data),
  getLatestPrediction: (shipmentId: number | string) => api.get(`/predictions/${shipmentId}/latest`),
  evaluatePrediction: (data: any) => api.post('/predictions/evaluate', data),
  getRescueRecommendations: () => api.get('/rescue/recommendations'),
  getRescueOptions: (shipmentId: number | string) => api.get(`/rescue/${shipmentId}/options`),
  approveRescue: (recId: number | string) => api.post(`/rescue/${recId}/approve`),
  rejectRescue: (recId: number | string) => api.post(`/rescue/${recId}/reject`),

  // Simulator
  triggerSimulatorTick: () => api.post('/simulator/tick'),
  startSimulator: () => api.post('/simulator/start'),
  stopSimulator: () => api.post('/simulator/stop'),
  getSimulatorStatus: () => api.get('/simulator/status'),
};

export default api;
