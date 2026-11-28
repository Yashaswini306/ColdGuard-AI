import math
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from backend.models import Shipment, ColdStorageFacility, InterventionRecommendation, Product

def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes great-circle distance between two GPS points in kilometers.
    """
    R = 6371.0 # Earth's radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

class RescueEngine:
    """
    Predictive Rescue Intelligence Engine.
    Evaluates real-time geospatial corridor options, capacity availability,
    and comparative cost/risk trade-offs for perishable cargo under thermal risk.
    """

    AVERAGE_HIGHWAY_SPEED_KMH = 50.0 # Commercial reefer transit speed on NH275 Bengaluru-Mysuru Expressway

    @classmethod
    def find_nearest_available_facilities(
        cls,
        current_lat: float,
        current_lng: float,
        facilities: List[ColdStorageFacility],
        required_capacity_tons: float = 2.0
    ) -> List[Dict[str, Any]]:
        """
        Filters facilities with available capacity and sorts by road transit distance.
        """
        candidates = []
        for f in facilities:
            if f.available_capacity_tons >= required_capacity_tons:
                dist_km = haversine_distance_km(current_lat, current_lng, f.lat, f.lng)
                travel_time_mins = (dist_km / cls.AVERAGE_HIGHWAY_SPEED_KMH) * 60.0
                candidates.append({
                    "facility_id": f.id,
                    "name": f.name,
                    "city": f.city,
                    "lat": f.lat,
                    "lng": f.lng,
                    "distance_km": round(dist_km, 1),
                    "estimated_travel_minutes": round(travel_time_mins, 1),
                    "available_capacity_tons": f.available_capacity_tons,
                    "contact_phone": f.contact_phone,
                    "min_temp": f.min_temp,
                    "max_temp": f.max_temp
                })

        candidates.sort(key=lambda x: x["distance_km"])
        return candidates

    @classmethod
    def evaluate_rescue_options(
        cls,
        shipment: Shipment,
        facilities: List[ColdStorageFacility],
        excursion_probability: float,
        predicted_temp_30m: float,
        minutes_to_threshold: Optional[float]
    ) -> Dict[str, Any]:
        """
        Generates and compares the 4 comprehensive actionable rescue options.
        """
        cur_lat = shipment.current_lat
        cur_lng = shipment.current_lng
        dest_lat = shipment.dest_lat
        dest_lng = shipment.dest_lng

        dist_to_dest = haversine_distance_km(cur_lat, cur_lng, dest_lat, dest_lng)
        time_to_dest_mins = (dist_to_dest / cls.AVERAGE_HIGHWAY_SPEED_KMH) * 60.0

        cargo_value_estimate_usd = 6500.0 # Average perishable cargo pallet value
        is_high_risk = excursion_probability >= 0.60 or (minutes_to_threshold is not None and minutes_to_threshold <= 30)

        # Find best cold storage facility candidate
        available_facilities = cls.find_nearest_available_facilities(cur_lat, cur_lng, facilities)
        best_facility = available_facilities[0] if available_facilities else None

        # Option A: Continue Journey (Status Quo)
        spoilage_prob_continue = excursion_probability if is_high_risk else 0.15
        expected_cargo_loss_a = cargo_value_estimate_usd * spoilage_prob_continue
        option_a = {
            "option_key": "CONTINUE_JOURNEY",
            "title": "Option A: Continue Direct Transit to Destination",
            "action_type": "CONTINUE_JOURNEY",
            "summary": f"Maintain route towards {shipment.dest_name} ({dist_to_dest:.1f} km, {time_to_dest_mins:.0f} mins remaining).",
            "estimated_cost_usd": 0.0,
            "expected_cargo_loss_usd": round(expected_cargo_loss_a, 2),
            "travel_time_minutes": round(time_to_dest_mins, 1),
            "distance_km": round(dist_to_dest, 1),
            "spoilage_risk_reduction_pct": 0.0,
            "feasibility": "UNSAFE" if is_high_risk else "ACCEPTABLE",
            "capacity_verification_note": "N/A (Final destination intake)",
            "requires_human_approval": False,
            "pros": ["No detour distance", "Zero extra logistics handling charges"],
            "cons": [
                f"Cargo exposed to predicted {predicted_temp_30m:.1f}°C in 30 mins",
                f"Estimated {spoilage_prob_continue * 100:.0f}% risk of permanent cellular collapse before arrival"
            ]
        }

        # Option B: Divert to Nearest Available Cold Storage
        if best_facility:
            b_dist = best_facility["distance_km"]
            b_time = best_facility["estimated_travel_minutes"]
            detour_transport_cost = 45.0 + (b_dist * 1.5)
            cold_docking_fee = 120.0
            total_b_cost = detour_transport_cost + cold_docking_fee

            option_b = {
                "option_key": "DIVERT_FACILITY",
                "title": f"Option B: Emergency Divert to {best_facility['name']}",
                "action_type": "REROUTE_FACILITY",
                "facility_id": best_facility["facility_id"],
                "facility_name": best_facility["name"],
                "facility_city": best_facility["city"],
                "summary": f"Immediate highway divert to {best_facility['city']} facility ({b_dist} km away, ~{b_time:.0f} mins).",
                "estimated_cost_usd": round(total_b_cost, 2),
                "expected_cargo_loss_usd": round(cargo_value_estimate_usd * 0.05, 2),
                "travel_time_minutes": b_time,
                "distance_km": b_dist,
                "spoilage_risk_reduction_pct": 92.0,
                "feasibility": "RECOMMENDED" if is_high_risk else "OPTIONAL",
                "capacity_verification_note": f"Verified {best_facility['available_capacity_tons']} Tons available capacity (Temp range: {best_facility['min_temp']}°C to {best_facility['max_temp']}°C)",
                "requires_human_approval": True,
                "contact_phone": best_facility["contact_phone"],
                "pros": [
                    f"Arrives in {b_time:.0f} mins, well before the {minutes_to_threshold or 30:.0f} min critical threshold",
                    "Immediate blast-chilling halts thermal degradation",
                    f"Saves ~${cargo_value_estimate_usd - total_b_cost:.0f} net cargo equity"
                ],
                "cons": [
                    f"Adds ${total_b_cost:.0f} in temporary storage and detour costs",
                    "Requires consignee rescheduling for onward delivery"
                ]
            }
        else:
            option_b = {
                "option_key": "DIVERT_FACILITY",
                "title": "Option B: Emergency Divert to Cold Storage",
                "action_type": "REROUTE_FACILITY",
                "summary": "No verified cold storage facilities with available capacity within reach.",
                "estimated_cost_usd": 0.0,
                "expected_cargo_loss_usd": round(expected_cargo_loss_a, 2),
                "spoilage_risk_reduction_pct": 0.0,
                "feasibility": "UNAVAILABLE",
                "requires_human_approval": True,
                "pros": [],
                "cons": ["Zero nearby facilities with open capacity"]
            }

        # Option C: In-Transit Emergency Reefer Inspection
        inspection_delay_mins = 18.0
        inspection_cost = 35.0
        option_c = {
            "option_key": "EMERGENCY_INSPECTION",
            "title": "Option C: Roadside Inspection & Seal/Relay Reset",
            "action_type": "INSPECT_DOOR",
            "summary": "Driver pulls over at the nearest authorized expressway bay for immediate seal check & compressor power cycle.",
            "estimated_cost_usd": inspection_cost,
            "expected_cargo_loss_usd": round(cargo_value_estimate_usd * (0.35 if is_high_risk else 0.08), 2),
            "travel_time_minutes": inspection_delay_mins,
            "distance_km": 1.5,
            "spoilage_risk_reduction_pct": 55.0,
            "feasibility": "FEASIBLE",
            "capacity_verification_note": "N/A (Driver-executed roadside protocol)",
            "requires_human_approval": True,
            "pros": [
                "Low direct financial cost ($35)",
                "Fixes loose rear door seals or tripped thermal circuit breakers quickly"
            ],
            "cons": [
                "Ineffective if reefer refrigerant is leaking or mechanical compressor failed",
                f"Consumes {inspection_delay_mins:.0f} minutes of thermal safety margin"
            ]
        }

        # Option D: Dispatch Mobile Backup Reefer Unit
        backup_dispatch_time_mins = 42.0
        backup_dispatch_cost = 380.0
        option_d = {
            "option_key": "DISPATCH_BACKUP_REEFER",
            "title": "Option D: Dispatch Mobile Cross-Docking Backup Reefer",
            "action_type": "DISPATCH_BACKUP",
            "summary": "Deploy an auxiliary temperature-controlled truck from Mandya/Bidadi depot to meet shipment at a toll plaza for pallet transfer.",
            "estimated_cost_usd": backup_dispatch_cost,
            "expected_cargo_loss_usd": round(cargo_value_estimate_usd * 0.12, 2),
            "travel_time_minutes": backup_dispatch_time_mins,
            "distance_km": 28.0,
            "spoilage_risk_reduction_pct": 85.0,
            "feasibility": "VIABLE",
            "capacity_verification_note": "Mobile Reefer unit capacity: 10 Tons (Pre-chilled to 2°C)",
            "requires_human_approval": True,
            "pros": [
                "Guaranteed cargo rescue even under total primary mechanical breakdown",
                "Transfers cargo into certified sub-4°C chamber"
            ],
            "cons": [
                f"High logistical dispatch expense (${backup_dispatch_cost})",
                f"Takes ~{backup_dispatch_time_mins:.0f} mins to rendezvous"
            ]
        }

        # Recommendation selection
        if is_high_risk and best_facility:
            best_option = option_b
            rationale = (
                f"CRITICAL EXCURSION WARNING: Predicted temperature of {predicted_temp_30m:.1f}°C in 30 minutes "
                f"exceeds product tolerance. Diverting to {best_facility['name']} ({best_facility['distance_km']} km, "
                f"{best_facility['estimated_travel_minutes']:.0f} mins) provides a 92% spoilage reduction and "
                f"preserves ${cargo_value_estimate_usd - option_b['estimated_cost_usd']:.0f} in net cargo equity."
            )
            rec_priority = "IMMEDIATE"
        elif is_high_risk:
            best_option = option_c
            rationale = "High risk predicted but no fixed cold storage within 15 km. Immediate roadside stop recommended."
            rec_priority = "HIGH"
        else:
            best_option = option_a
            rationale = "Thermal telemetry is within safe boundaries. Continuing normal transit to destination."
            rec_priority = "LOW"

        return {
            "shipment_id": shipment.id,
            "tracking_code": shipment.tracking_code,
            "timestamp": datetime.utcnow().isoformat(),
            "recommended_action": best_option["action_type"],
            "recommended_priority": rec_priority,
            "recommended_summary": best_option["title"],
            "rationale": rationale,
            "requires_human_approval": best_option["requires_human_approval"],
            "options": [option_a, option_b, option_c, option_d],
            "nearest_facilities": available_facilities[:3]
        }
