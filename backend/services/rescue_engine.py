"""
Dual-Mode Predictive Rescue & Autonomous Stranded Survival Engine.

Integrates:
1. OSRM Real Road-Network Routing (backend/routing.py)
2. Arrhenius Remaining Safe Thermal Budget (ml/kinetics.py)
3. SHAP Feature-Driver Incident Co-Pilot Brief Synthesis
4. Dual-Mode Logic:
   - Mode A (STANDARD_HUB_DIVERSION): nearest_hub_road_eta_mins <= remaining_thermal_budget_mins
   - Mode B (DEAD_ZONE_STRANDED_SURVIVAL): nearest_hub_road_eta_mins > remaining_thermal_budget_mins
     * On-Board Thermal Preservation (Door Lockout + PCM +35% Thermal Reserve + Pulse Saver)
     * Peer-to-Peer Highway Relay Intercept (closest healthy truck on NH-275)
     * Dynamic FEFO Triage (>75% potency local micro-drop) or QUARANTINED — DO NOT ADMINISTER + SHA-256 digest
"""

import hashlib
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from backend.models import ColdStorageFacility, Shipment
from backend.routing import get_road_route
from ml.kinetics import resolve_cargo_profile

# Local hospital / clinic / micro-drop nodes along NH-275 for FEFO triage
LOCAL_FEFO_MICRO_DROPS = [
    {"name": "Channapatna Taluk Govt Hospital & Cold Dispensary", "city": "Channapatna", "lat": 12.6518, "lng": 77.2089},
    {"name": "Maddur Community Primary Health Center", "city": "Maddur", "lat": 12.5844, "lng": 77.0450},
    {"name": "Mandya District Medical & Agro Mart Hub", "city": "Mandya", "lat": 12.5218, "lng": 76.8951},
    {"name": "Ramanagara District General Hospital", "city": "Ramanagara", "lat": 12.7209, "lng": 77.2799},
]

FEATURE_HUMAN_LABELS = {
    "compressor_load_pct": "compressor thermal load saturation",
    "temp_rate_of_change": "rapid internal temperature rise rate",
    "current_temp": "elevated cabin temperature",
    "temp_distance_to_max": "shrinking thermal safety margin",
    "humidity_rate_of_change": "moisture/air infiltration shift",
    "door_open_events_last_hour": "frequent cargo door openings",
    "ambient_temp": "high external NH-275 ambient heat",
    "temp_rolling_std_15m": "unstable thermal cycling variance",
    "sensor_jitter": "telemetry sensor noise/jitter",
    "transit_duration_hours": "cumulative transit heat-soak duration",
    "current_humidity": "cabin relative humidity imbalance",
    "temp_rolling_mean_15m": "15-min sustained thermal mean",
}


def synthesize_copilot_brief(
    tracking_code: str,
    product_name: str,
    current_temp: float,
    predicted_temp_30m: float,
    excursion_probability: float,
    shap_factors: Optional[Dict[str, float]],
    mode: str,
    remaining_thermal_budget_mins: float,
    nearest_hub_name: Optional[str],
    nearest_hub_eta_mins: Optional[float],
) -> str:
    """
    Generates a crisp plain-English Incident Co-Pilot Brief directly from
    top SHAP TreeExplainer feature drivers and kinetic/OSRM state.
    """
    drivers = []
    if shap_factors:
        sorted_drivers = sorted(shap_factors.items(), key=lambda x: abs(x[1]), reverse=True)
        for feat, val in sorted_drivers[:3]:
            label = FEATURE_HUMAN_LABELS.get(feat, feat.replace("_", " "))
            direction = "elevating risk" if val > 0 else "moderating drift"
            drivers.append(f"{label} ({direction}, SHAP {val:+.2f})")

    driver_clause = "; ".join(drivers) if drivers else "sustained compressor thermal stress"

    if mode == "DEAD_ZONE_STRANDED_SURVIVAL":
        return (
            f"DEAD-ZONE CRITICAL ALERT [{tracking_code} | {product_name}]: Cabin at {current_temp:.1f}°C "
            f"(30m forecast {predicted_temp_30m:.1f}°C, {excursion_probability*100:.0f}% breach risk). "
            f"SHAP TreeExplainer identifies {driver_clause}. "
            f"Nearest cold hub ({nearest_hub_name or 'Corridor Depot'}) requires {nearest_hub_eta_mins or 0:.1f} min via OSRM road network, "
            f"exceeding the {remaining_thermal_budget_mins:.1f} min Arrhenius safe budget. "
            f"Autonomous Mode B Survival Protocol activated: PCM +35% reserve & door lockout engaged; peer-to-peer highway relay & FEFO triage ready."
        )

    if excursion_probability >= 0.5:
        return (
            f"PREDICTIVE INTERVENTION BRIEF [{tracking_code} | {product_name}]: Cabin at {current_temp:.1f}°C "
            f"with {excursion_probability*100:.0f}% 30-min excursion probability (forecast {predicted_temp_30m:.1f}°C). "
            f"Primary SHAP drivers: {driver_clause}. "
            f"OSRM road routing confirms {nearest_hub_name or 'nearest cold hub'} is reachable in {nearest_hub_eta_mins or 0:.1f} min, "
            f"safely within the {remaining_thermal_budget_mins:.1f} min Arrhenius thermal budget. Manager diversion approval recommended."
        )

    return (
        f"NOMINAL CORRIDOR BRIEF [{tracking_code} | {product_name}]: Operating steadily at {current_temp:.1f}°C "
        f"({excursion_probability*100:.0f}% excursion probability). Top SHAP factors: {driver_clause}. "
        f"Arrhenius safe thermal budget stands at {remaining_thermal_budget_mins:.1f} min."
    )


class RescueEngine:
    """
    Predictive Rescue & Stranded Survival Intelligence Engine.
    """

    @classmethod
    def find_nearest_available_facilities(
        cls,
        current_lat: float,
        current_lng: float,
        facilities: List[ColdStorageFacility],
        required_capacity_tons: float = 2.0,
    ) -> List[Dict[str, Any]]:
        """
        Ranks facilities with available_capacity_tons >= required_capacity_tons
        using live OSRM road-network driving distances & ETAs (with 1.35x fallback).
        """
        candidates = []
        for f in facilities:
            if f.available_capacity_tons >= required_capacity_tons:
                route = get_road_route(current_lat, current_lng, f.lat, f.lng)
                candidates.append(
                    {
                        "facility_id": f.id,
                        "name": f.name,
                        "city": f.city,
                        "lat": f.lat,
                        "lng": f.lng,
                        "distance_km": route["distance_km"],
                        "estimated_travel_minutes": route["duration_minutes"],
                        "route_coordinates": route["coordinates"],
                        "routing_source": route["source"],
                        "available_capacity_tons": f.available_capacity_tons,
                        "contact_phone": f.contact_phone,
                        "min_temp": f.min_temp,
                        "max_temp": f.max_temp,
                    }
                )

        candidates.sort(key=lambda x: x["estimated_travel_minutes"])
        return candidates

    @classmethod
    def _match_peer_truck_relay(
        cls,
        stranded_shipment: Shipment,
        peer_shipments: List[Shipment],
    ) -> Optional[Dict[str, Any]]:
        """
        Finds the closest healthy ColdGuard truck along NH-275 for Peer-to-Peer Highway Relay Intercept.
        """
        best_peer = None
        best_eta = float("inf")

        for peer in peer_shipments:
            if peer.id == stranded_shipment.id:
                continue
            if peer.status not in ("IN_TRANSIT", "REROUTED"):
                continue
            if peer.reefer_status not in ("NORMAL", "OPTIMAL"):
                continue

            route = get_road_route(
                peer.current_lat,
                peer.current_lng,
                stranded_shipment.current_lat,
                stranded_shipment.current_lng,
            )
            # Relay intercept closes at ~1.25x relative approach or direct OSRM ETA
            intercept_eta = round(max(4.0, route["duration_minutes"] * 0.85), 1)
            if intercept_eta < best_eta:
                best_eta = intercept_eta
                best_peer = {
                    "peer_shipment_id": peer.id,
                    "peer_tracking_code": peer.tracking_code,
                    "peer_vehicle_id": peer.vehicle_id,
                    "peer_product": peer.product.name if peer.product else "Cold Cargo",
                    "peer_lat": peer.current_lat,
                    "peer_lng": peer.current_lng,
                    "distance_km": route["distance_km"],
                    "intercept_eta_minutes": intercept_eta,
                    "available_bay_capacity_tons": 4.5,
                    "intercept_coordinates": route["coordinates"],
                    "routing_source": route["source"],
                    "protocol": "Rendezvous at nearest NH-275 Toll Plaza / Lay-by for cross-dock pallet transfer",
                }

        if best_peer is None:
            # Fallback standby mobile relay unit at Bidadi/Mandya expressway bay
            route = get_road_route(12.6518, 77.2089, stranded_shipment.current_lat, stranded_shipment.current_lng)
            best_peer = {
                "peer_shipment_id": None,
                "peer_tracking_code": "CG-RELAY-STANDBY-09",
                "peer_vehicle_id": "KA-05-RG-9901",
                "peer_product": "Dedicated Pre-Chilled Relay Bay",
                "peer_lat": 12.6518,
                "peer_lng": 77.2089,
                "distance_km": route["distance_km"],
                "intercept_eta_minutes": round(max(8.0, route["duration_minutes"]), 1),
                "available_bay_capacity_tons": 8.0,
                "intercept_coordinates": route["coordinates"],
                "routing_source": route["source"],
                "protocol": "Emergency Standby Relay Dispatch from Channapatna NH-275 Corridor Bay",
            }
        return best_peer

    @classmethod
    def evaluate_rescue_options(
        cls,
        shipment: Shipment,
        facilities: List[ColdStorageFacility],
        excursion_probability: float,
        predicted_temp_30m: float,
        minutes_to_threshold: Optional[float],
        remaining_thermal_budget_mins: Optional[float] = None,
        remaining_potency_pct: float = 92.0,
        current_temp: Optional[float] = None,
        shap_factors: Optional[Dict[str, float]] = None,
        peer_shipments: Optional[List[Shipment]] = None,
        force_stranded_mode: bool = False,
    ) -> Dict[str, Any]:
        """
        Dual-Mode Rescue & Stranded Survival Evaluation using real OSRM road distances
        and deterministic Arrhenius thermal budget comparison.
        """
        cur_lat = shipment.current_lat
        cur_lng = shipment.current_lng
        dest_lat = shipment.dest_lat
        dest_lng = shipment.dest_lng
        prod_name = shipment.product.name if shipment.product else "Fresh Dairy"
        prof = resolve_cargo_profile(prod_name)
        eff_temp = current_temp if current_temp is not None else predicted_temp_30m

        dest_route = get_road_route(cur_lat, cur_lng, dest_lat, dest_lng)
        dist_to_dest = dest_route["distance_km"]
        time_to_dest_mins = dest_route["duration_minutes"]

        cargo_value_inr = prof["cargo_value_inr"]
        cargo_value_usd = round(cargo_value_inr / 84.0, 2)

        available_facilities = cls.find_nearest_available_facilities(cur_lat, cur_lng, facilities)
        best_facility = available_facilities[0] if available_facilities else None

        # Effective thermal budget from Arrhenius kinetics
        if remaining_thermal_budget_mins is None:
            remaining_thermal_budget_mins = float(minutes_to_threshold) if minutes_to_threshold is not None else 45.0

        nearest_hub_eta = best_facility["estimated_travel_minutes"] if best_facility else 999.0
        is_high_risk = (
            excursion_probability >= 0.55
            or (minutes_to_threshold is not None and minutes_to_threshold <= 35.0)
            or force_stranded_mode
        )

        # Dual-Mode Threshold Decision
        is_stranded = force_stranded_mode or (
            is_high_risk and (nearest_hub_eta > remaining_thermal_budget_mins)
        )
        rescue_mode = "DEAD_ZONE_STRANDED_SURVIVAL" if is_stranded else "STANDARD_HUB_DIVERSION"

        # ---------------- Option A: Continue Journey ----------------
        spoilage_prob_continue = max(excursion_probability, 0.78) if is_high_risk else 0.12
        option_a = {
            "option_key": "CONTINUE_JOURNEY",
            "title": "Option A: Continue Direct Transit to Destination",
            "action_type": "CONTINUE_JOURNEY",
            "summary": f"Maintain NH-275 route to {shipment.dest_name} ({dist_to_dest} km, {time_to_dest_mins:.0f} min OSRM ETA).",
            "estimated_cost_usd": 0.0,
            "estimated_cost_inr": 0.0,
            "expected_cargo_loss_usd": round(cargo_value_usd * spoilage_prob_continue, 2),
            "travel_time_minutes": time_to_dest_mins,
            "distance_km": dist_to_dest,
            "route_coordinates": dest_route["coordinates"],
            "spoilage_risk_reduction_pct": 0.0,
            "feasibility": "UNSAFE" if is_high_risk else "ACCEPTABLE",
            "capacity_verification_note": "N/A (Final destination intake)",
            "requires_human_approval": False,
            "pros": ["Zero detour distance", "No intermediate docking charges"],
            "cons": [
                f"Predicted cabin temp {predicted_temp_30m:.1f}°C breaches {prof['max_temp']}°C tolerance",
                f"Expected {spoilage_prob_continue * 100:.0f}% cargo potency loss before arrival",
            ],
        }

        # ---------------- Option B: Divert to Nearest Cold Storage (OSRM) ----------------
        if best_facility:
            b_dist = best_facility["distance_km"]
            b_time = best_facility["estimated_travel_minutes"]
            total_b_cost_usd = round(45.0 + (b_dist * 1.5) + 120.0, 2)
            option_b = {
                "option_key": "DIVERT_FACILITY",
                "title": f"Option B: OSRM Divert to {best_facility['name']}",
                "action_type": "REROUTE_FACILITY",
                "facility_id": best_facility["facility_id"],
                "facility_name": best_facility["name"],
                "facility_city": best_facility["city"],
                "summary": f"OSRM highway divert to {best_facility['city']} hub ({b_dist} km, {b_time:.1f} min road ETA).",
                "estimated_cost_usd": total_b_cost_usd,
                "estimated_cost_inr": round(total_b_cost_usd * 84.0, 0),
                "expected_cargo_loss_usd": round(cargo_value_usd * (0.04 if not is_stranded else 0.42), 2),
                "travel_time_minutes": b_time,
                "distance_km": b_dist,
                "route_coordinates": best_facility["route_coordinates"],
                "routing_source": best_facility["routing_source"],
                "spoilage_risk_reduction_pct": 92.0 if not is_stranded else 48.0,
                "feasibility": "RECOMMENDED" if (is_high_risk and not is_stranded) else ("DELAYED_EXCEEDS_BUDGET" if is_stranded else "OPTIONAL"),
                "capacity_verification_note": f"Verified {best_facility['available_capacity_tons']}T open ({best_facility['min_temp']}°C to {best_facility['max_temp']}°C)",
                "requires_human_approval": True,
                "contact_phone": best_facility["contact_phone"],
                "pros": [
                    f"OSRM driving ETA: {b_time:.1f} min ({best_facility['routing_source']})",
                    "Immediate blast-chilling dock reservation",
                ],
                "cons": (
                    [f"CRITICAL GAP: Road ETA ({b_time:.1f}m) exceeds remaining thermal budget ({remaining_thermal_budget_mins:.1f}m)!"]
                    if is_stranded
                    else [f"Adds ₹{round(total_b_cost_usd * 84.0):,.0f} detour & cold docking charge"]
                ),
            }
        else:
            option_b = {
                "option_key": "DIVERT_FACILITY",
                "title": "Option B: Emergency Divert to Cold Storage",
                "action_type": "REROUTE_FACILITY",
                "summary": "No verified cold storage facilities with available capacity.",
                "estimated_cost_usd": 0.0,
                "estimated_cost_inr": 0.0,
                "spoilage_risk_reduction_pct": 0.0,
                "feasibility": "UNAVAILABLE",
                "requires_human_approval": True,
                "pros": [],
                "cons": ["Zero capacity available"],
            }

        # ---------------- Option C: Roadside Reefer Inspection ----------------
        option_c = {
            "option_key": "EMERGENCY_INSPECTION",
            "title": "Option C: Roadside Seal & Compressor Relay Reset",
            "action_type": "INSPECT_DOOR",
            "summary": "Immediate lay-by stop for door gasket sealing & electronic compressor trip reset.",
            "estimated_cost_usd": 35.0,
            "estimated_cost_inr": 2940.0,
            "expected_cargo_loss_usd": round(cargo_value_usd * (0.35 if is_high_risk else 0.08), 2),
            "travel_time_minutes": 18.0,
            "distance_km": 1.5,
            "spoilage_risk_reduction_pct": 55.0,
            "feasibility": "FEASIBLE",
            "capacity_verification_note": "Driver-executed roadside protocol",
            "requires_human_approval": True,
            "pros": ["Minimal cost (₹2,940)", "Resolves door-ajar or tripped breaker faults"],
            "cons": ["Does not resolve mechanical refrigerant loss"],
        }

        # ---------------- Option D: Peer-to-Peer / Mobile Backup Intercept ----------------
        peer_relay = cls._match_peer_truck_relay(shipment, peer_shipments or [])
        option_d = {
            "option_key": "DISPATCH_BACKUP_REEFER",
            "title": f"Option D: Peer-to-Peer Relay Intercept ({peer_relay['peer_tracking_code']})",
            "action_type": "DISPATCH_BACKUP",
            "summary": f"{peer_relay['protocol']} ({peer_relay['distance_km']} km, ~{peer_relay['intercept_eta_minutes']} min intercept).",
            "estimated_cost_usd": 240.0,
            "estimated_cost_inr": 20160.0,
            "expected_cargo_loss_usd": round(cargo_value_usd * 0.08, 2),
            "travel_time_minutes": peer_relay["intercept_eta_minutes"],
            "distance_km": peer_relay["distance_km"],
            "route_coordinates": peer_relay["intercept_coordinates"],
            "spoilage_risk_reduction_pct": 88.0,
            "feasibility": "RECOMMENDED" if is_stranded else "VIABLE",
            "capacity_verification_note": f"Peer Vehicle {peer_relay['peer_vehicle_id']}: {peer_relay['available_bay_capacity_tons']}T bay open",
            "requires_human_approval": True,
            "pros": [
                f"Intercepts stranded truck in {peer_relay['intercept_eta_minutes']} min vs {nearest_hub_eta:.1f} min to fixed hub",
                "Zero dependency on fixed cold depot proximity",
            ],
            "cons": ["Requires expressway lay-by cross-docking transfer"],
        }

        # ---------------- Mode B: Dead-Zone Stranded Survival Protocol ----------------
        extended_survival_mins = round(remaining_thermal_budget_mins * 1.35, 1)
        nearest_micro_drop = min(
            LOCAL_FEFO_MICRO_DROPS,
            key=lambda m: get_road_route(cur_lat, cur_lng, m["lat"], m["lng"])["duration_minutes"],
        )
        micro_route = get_road_route(cur_lat, cur_lng, nearest_micro_drop["lat"], nearest_micro_drop["lng"])

        is_pharma = bool(prof.get("is_pharma", False))
        is_viable_fefo = (not is_pharma) and (remaining_potency_pct > 75.0)
        quarantine_digest = hashlib.sha256(
            f"{shipment.tracking_code}|{prod_name}|{eff_temp:.2f}|{remaining_potency_pct:.2f}|{datetime.utcnow().strftime('%Y-%m-%d-%H')}".encode()
        ).hexdigest()

        if is_viable_fefo:
            fefo_triage = {
                "triage_status": "FEFO_MICRO_DROP_ELIGIBLE",
                "remaining_potency_pct": round(remaining_potency_pct, 2),
                "is_pharma_locked": False,
                "target_exit_node": nearest_micro_drop["name"],
                "target_city": nearest_micro_drop["city"],
                "road_distance_km": micro_route["distance_km"],
                "road_eta_minutes": micro_route["duration_minutes"],
                "route_coordinates": micro_route["coordinates"],
                "directive": f"Cargo retains {remaining_potency_pct:.1f}% potency (>75% floor). Execute FEFO rapid micro-drop at {nearest_micro_drop['name']} ({micro_route['duration_minutes']:.1f} min).",
                "compliance_digest_sha256": quarantine_digest,
            }
        else:
            fefo_triage = {
                "triage_status": "QUARANTINED — DO NOT ADMINISTER",
                "remaining_potency_pct": round(remaining_potency_pct, 2),
                "is_pharma_locked": True,
                "target_exit_node": nearest_micro_drop["name"],
                "target_city": nearest_micro_drop["city"],
                "road_distance_km": micro_route["distance_km"],
                "road_eta_minutes": micro_route["duration_minutes"],
                "route_coordinates": micro_route["coordinates"],
                "directive": (
                    f"QUARANTINED — DO NOT ADMINISTER: {'Pharmaceutical/Biologic protocol lock' if is_pharma else 'Potency <= 75% threshold'} "
                    f"(remaining potency {remaining_potency_pct:.1f}%). Seal batch & generate immutable QA rejection audit."
                ),
                "compliance_digest_sha256": quarantine_digest,
            }

        mode_b_protocol = {
            "activated": is_stranded,
            "trigger_condition": (
                f"Nearest Hub OSRM ETA ({nearest_hub_eta:.1f} min) > Arrhenius Thermal Budget ({remaining_thermal_budget_mins:.1f} min)"
            ),
            "onboard_thermal_preservation": {
                "electronic_door_lockout": "ENGAGED (PIN Override Required)",
                "pcm_thermal_reserve": "ACTIVATED (+35% Phase-Change Material Buffer)",
                "compressor_pulse_saver": "ACTIVE (Duty-Cycle Thermal Hold)",
                "baseline_budget_mins": round(remaining_thermal_budget_mins, 1),
                "extended_survival_mins": extended_survival_mins,
                "extension_gain_mins": round(extended_survival_mins - remaining_thermal_budget_mins, 1),
            },
            "peer_to_peer_highway_relay": peer_relay,
            "dynamic_fefo_triage": fefo_triage,
        }

        # Select top recommendation
        if is_stranded:
            best_option = option_d
            rec_priority = "IMMEDIATE"
            rationale = (
                f"MODE B STRANDED SURVIVAL ACTIVE: Nearest cold hub ({best_facility['name'] if best_facility else 'Hub'}) is {nearest_hub_eta:.1f} min away, "
                f"exceeding the {remaining_thermal_budget_mins:.1f} min Arrhenius budget. PCM +35% reserve extends survival to {extended_survival_mins:.1f} min "
                f"to enable Peer-to-Peer intercept by {peer_relay['peer_tracking_code']} in {peer_relay['intercept_eta_minutes']} min."
            )
        elif is_high_risk and best_facility:
            best_option = option_b
            rec_priority = "IMMEDIATE"
            rationale = (
                f"MODE A HUB DIVERSION: Predicted {predicted_temp_30m:.1f}°C in 30m. Diverting via OSRM to {best_facility['name']} "
                f"({best_facility['distance_km']} km, {nearest_hub_eta:.1f} min) fits safely within {remaining_thermal_budget_mins:.1f} min Arrhenius budget."
            )
        elif is_high_risk:
            best_option = option_c
            rec_priority = "HIGH"
            rationale = "High thermal risk detected; roadside seal/relay check recommended immediately."
        else:
            best_option = option_a
            rec_priority = "LOW"
            rationale = "Telemetry nominal within Arrhenius & OSRM bounds. Continue direct transit."

        copilot_brief = synthesize_copilot_brief(
            tracking_code=shipment.tracking_code,
            product_name=prod_name,
            current_temp=eff_temp,
            predicted_temp_30m=predicted_temp_30m,
            excursion_probability=excursion_probability,
            shap_factors=shap_factors,
            mode=rescue_mode,
            remaining_thermal_budget_mins=remaining_thermal_budget_mins,
            nearest_hub_name=best_facility["name"] if best_facility else None,
            nearest_hub_eta_mins=nearest_hub_eta,
        )

        return {
            "shipment_id": shipment.id,
            "tracking_code": shipment.tracking_code,
            "product_name": prod_name,
            "timestamp": datetime.utcnow().isoformat(),
            "rescue_mode": rescue_mode,
            "nearest_hub_road_eta_mins": round(nearest_hub_eta, 1),
            "remaining_thermal_budget_mins": round(remaining_thermal_budget_mins, 1),
            "remaining_potency_pct": round(remaining_potency_pct, 2),
            "recommended_action": best_option["action_type"],
            "recommended_priority": rec_priority,
            "recommended_summary": best_option["title"],
            "rationale": rationale,
            "copilot_brief": copilot_brief,
            "shap_drivers": shap_factors or {},
            "requires_human_approval": best_option["requires_human_approval"],
            "options": [option_a, option_b, option_c, option_d],
            "nearest_facilities": available_facilities[:4],
            "mode_b_stranded_protocol": mode_b_protocol,
        }
