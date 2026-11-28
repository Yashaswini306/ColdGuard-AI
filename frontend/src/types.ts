export interface User {
  id: number;
  email: string;
  full_name: string;
  role: 'admin' | 'logistics_manager';
  created_at: string;
}

export interface Product {
  id: number;
  name: string;
  min_temp: number;
  max_temp: number;
  optimal_temp: number;
  min_humidity: number;
  max_humidity: number;
  shelf_life_hours: number;
  q10_factor: number;
}

export interface ColdStorageFacility {
  id: number;
  name: string;
  city: string;
  lat: number;
  lng: number;
  available_capacity_tons: number;
  min_temp: number;
  max_temp: number;
  contact_phone: string;
  created_at: string;
}

export interface SensorReading {
  id: number;
  shipment_id: number;
  sensor_id: string;
  timestamp: string;
  temperature: number;
  humidity: number;
  lat: number;
  lng: number;
  is_simulated: boolean;
}

export interface Prediction {
  id: number;
  shipment_id: number;
  timestamp: string;
  excursion_probability: number;
  predicted_temp_30m: number;
  minutes_to_threshold: number | null;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  confidence_level: number;
  uncertainty_reason: string | null;
  shap_factors: Record<string, number>;
}

export interface ProductConditionHistory {
  id: number;
  shipment_id: number;
  timestamp: string;
  condition_score: number;
  cumulative_degree_hours: number;
  remaining_shelf_life_hours: number;
  risk_category: 'OPTIMAL' | 'ACCEPTABLE' | 'AT_RISK' | 'SPOILED';
}

export interface Alert {
  id: number;
  shipment_id: number;
  timestamp: string;
  alert_type: string;
  severity: 'INFO' | 'WARNING' | 'CRITICAL';
  message: string;
  is_acknowledged: boolean;
  resolved_at: string | null;
}

export interface Incident {
  id: number;
  shipment_id: number;
  timestamp: string;
  title: string;
  description: string;
  severity: 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: 'OPEN' | 'MITIGATING' | 'RESOLVED' | 'CLOSED';
  action_taken: string | null;
}

export interface RescueOption {
  option_key: string;
  title: string;
  action_type: string;
  summary: string;
  estimated_cost_usd: number;
  expected_cargo_loss_usd?: number;
  travel_time_minutes?: number;
  distance_km?: number;
  spoilage_risk_reduction_pct: number;
  feasibility: 'RECOMMENDED' | 'FEASIBLE' | 'VIABLE' | 'UNSAFE' | 'OPTIONAL' | 'UNAVAILABLE';
  capacity_verification_note?: string;
  requires_human_approval: boolean;
  contact_phone?: string;
  pros: string[];
  cons: string[];
}

export interface RescuePlan {
  shipment_id: number;
  tracking_code: string;
  timestamp: string;
  recommended_action: string;
  recommended_priority: 'IMMEDIATE' | 'HIGH' | 'MEDIUM' | 'LOW';
  recommended_summary: string;
  rationale: string;
  requires_human_approval: boolean;
  options: RescueOption[];
  nearest_facilities: Array<{
    facility_id: number;
    name: string;
    city: string;
    lat: number;
    lng: number;
    distance_km: number;
    estimated_travel_minutes: number;
    available_capacity_tons: number;
    contact_phone: string;
    min_temp: number;
    max_temp: number;
  }>;
}

export interface InterventionRecommendation {
  id: number;
  shipment_id: number;
  facility_id: number | null;
  timestamp: string;
  action_type: string;
  priority: string;
  rationale: string;
  estimated_time_minutes: number | null;
  distance_km: number | null;
  status: 'PROPOSED' | 'ACCEPTED' | 'REJECTED' | 'EXECUTED';
  facility?: ColdStorageFacility;
}

export interface Shipment {
  id: number;
  tracking_code: string;
  product_id: number;
  origin_name: string;
  origin_lat: number;
  origin_lng: number;
  dest_name: string;
  dest_lat: number;
  dest_lng: number;
  current_lat: number;
  current_lng: number;
  departure_time: string;
  eta: string;
  status: 'IN_TRANSIT' | 'REROUTED' | 'DELIVERED' | 'COMPROMISED';
  initial_quality_score: number;
  vehicle_id: string;
  reefer_status: 'NORMAL' | 'DEGRADED' | 'FAILED' | 'CRITICAL';
  created_at: string;
  product?: Product;
}

export interface ShipmentDetail extends Shipment {
  sensor_readings: SensorReading[];
  predictions: Prediction[];
  condition_history: ProductConditionHistory[];
  alerts: Alert[];
  incidents: Incident[];
  interventions: InterventionRecommendation[];
}

export interface SensorTrustEvaluation {
  shipment_id: number;
  current_temperature: number;
  current_humidity: number;
  sensor_health_score: number;
  data_quality_status: 'TRUSTED' | 'DEGRADED' | 'UNRELIABLE';
  prediction_confidence: 'HIGH' | 'MEDIUM' | 'LOW';
  reasons: string[];
  penalties_applied: number;
  reading_count_analyzed: number;
}

export interface DashboardKPIs {
  timestamp: string;
  total_active_shipments: number;
  critical_risk_count: number;
  high_risk_count: number;
  safe_nominal_count: number;
  average_sensor_trust_score: number;
  unacknowledged_alerts_count: number;
  coldchain_compliance_rate_pct: number;
  estimated_cargo_equity_protected_usd: number;
  corridor_overview: {
    name: string;
    total_facilities: number;
    ambient_temp_celsius: number;
    expressway_traffic_flow: string;
  };
  active_shipments: Array<{
    id: number;
    tracking_code: string;
    product_name: string;
    vehicle_id: string;
    status: string;
    reefer_status: string;
    current_temp: number;
    current_humidity: number;
    product_min_temp: number;
    product_max_temp: number;
    predicted_temp_30m: number;
    excursion_probability: number;
    risk_level: string;
    condition_score: number;
    remaining_shelf_life_hours: number;
    current_lat: number;
    current_lng: number;
  }>;
}

export interface DPCBComparison {
  current_instantaneous_temp: number;
  remaining_budget_gap_hours: number;
  scientific_narrative: string;
  shipment_a: {
    condition_score: number;
    cumulative_degree_hours: number;
    remaining_shelf_life_hours: number;
    risk_category: string;
  };
  shipment_b: {
    condition_score: number;
    cumulative_degree_hours: number;
    remaining_shelf_life_hours: number;
    risk_category: string;
  };
}
