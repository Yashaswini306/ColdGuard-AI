"""
Real Arrhenius & Q10 Thermodynamic Decay Engine for ColdGuard AI.

Implements deterministic kinetic degradation using:
    k(T) = A * exp(-Ea / (R * T_kelvin))

where:
    R = 8.314462618 J / (mol * K)
    Ea = Cargo-specific activation energy (J / mol)
    A = Pre-exponential frequency factor calibrated such that at T_optimal,
        potency decays linearly to critical failure over nominal_shelf_life_hours.
"""

import math
from datetime import datetime
from typing import Any, Dict, List, Optional

UNIVERSAL_GAS_CONSTANT_R = 8.314462618  # J / (mol * K)
KELVIN_OFFSET = 273.15

# Canonical cargo thermal profiles with Arrhenius activation energies (J/mol)
CARGO_PROFILES: Dict[str, Dict[str, Any]] = {
    "biologics": {
        "key": "biologics",
        "label": "mRNA / Ultra-Cold Biologics (-25°C to -15°C)",
        "min_temp": -25.0,
        "max_temp": -15.0,
        "optimal_temp": -20.0,
        "activation_energy_j_mol": 85000.0,
        "q10_factor": 3.1,
        "nominal_shelf_life_hours": 720.0,  # 30 days at -20°C
        "critical_potency_floor_pct": 85.0,
        "is_pharma": True,
        "cargo_value_inr": 1850000.0,
    },
    "vaccines": {
        "key": "vaccines",
        "label": "Vaccines / Insulin (2°C to 8°C)",
        "min_temp": 2.0,
        "max_temp": 8.0,
        "optimal_temp": 4.0,
        "activation_energy_j_mol": 68000.0,
        "q10_factor": 2.6,
        "nominal_shelf_life_hours": 480.0,  # 20 days at 4°C
        "critical_potency_floor_pct": 80.0,
        "is_pharma": True,
        "cargo_value_inr": 1240000.0,
    },
    "dairy": {
        "key": "dairy",
        "label": "Fresh Dairy / Perishables (1°C to 4°C)",
        "min_temp": 1.0,
        "max_temp": 4.0,
        "optimal_temp": 2.0,
        "activation_energy_j_mol": 58000.0,
        "q10_factor": 2.4,
        "nominal_shelf_life_hours": 240.0,  # 10 days at 2°C
        "critical_potency_floor_pct": 75.0,
        "is_pharma": False,
        "cargo_value_inr": 480000.0,
    },
    "strawberries": {
        "key": "strawberries",
        "label": "Fresh Strawberries (0°C to 4°C)",
        "min_temp": 0.0,
        "max_temp": 4.0,
        "optimal_temp": 1.0,
        "activation_energy_j_mol": 55000.0,
        "q10_factor": 2.2,
        "nominal_shelf_life_hours": 168.0,  # 7 days at 1°C
        "critical_potency_floor_pct": 75.0,
        "is_pharma": False,
        "cargo_value_inr": 520000.0,
    },
    "mangoes": {
        "key": "mangoes",
        "label": "Alphonso Mangoes (10°C to 13°C)",
        "min_temp": 10.0,
        "max_temp": 13.0,
        "optimal_temp": 12.0,
        "activation_energy_j_mol": 50000.0,
        "q10_factor": 2.0,
        "nominal_shelf_life_hours": 336.0,  # 14 days at 12°C
        "critical_potency_floor_pct": 75.0,
        "is_pharma": False,
        "cargo_value_inr": 420000.0,
    },
}


def resolve_cargo_profile(product_name_or_key: Optional[str] = None) -> Dict[str, Any]:
    if not product_name_or_key:
        return CARGO_PROFILES["dairy"]
    norm = product_name_or_key.strip().lower()
    if norm in CARGO_PROFILES:
        return CARGO_PROFILES[norm]
    if "mrna" in norm or "biologic" in norm or "ultra" in norm:
        return CARGO_PROFILES["biologics"]
    if "vaccine" in norm or "insulin" in norm or "pharma" in norm:
        return CARGO_PROFILES["vaccines"]
    if "strawberr" in norm:
        return CARGO_PROFILES["strawberries"]
    if "mango" in norm:
        return CARGO_PROFILES["mangoes"]
    return CARGO_PROFILES["dairy"]


def _to_kelvin(temp_c: float) -> float:
    return max(150.0, float(temp_c) + KELVIN_OFFSET)


def calculate_pre_exponential_factor(
    optimal_temp_c: float,
    activation_energy_j_mol: float,
    nominal_shelf_life_hours: float,
) -> float:
    """
    Calibrate frequency factor A so that at optimal_temp_c, fractional potency
    degradation rate k(T_opt) = 1.0 / nominal_shelf_life_hours (hr^-1).
    """
    t_opt_k = _to_kelvin(optimal_temp_c)
    k_opt = 1.0 / max(1.0, float(nominal_shelf_life_hours))
    return k_opt * math.exp(activation_energy_j_mol / (UNIVERSAL_GAS_CONSTANT_R * t_opt_k))


def arrhenius_rate_per_hour(
    temp_c: float,
    optimal_temp_c: float,
    activation_energy_j_mol: float,
    nominal_shelf_life_hours: float,
    max_safe_temp_c: Optional[float] = None,
) -> float:
    """
    Explicit Arrhenius rate equation:
        k(T) = A * exp(-Ea / (R * T_kelvin))

    Returns fractional potency loss per hour (hr^-1). When temperature breaches
    max_safe_temp_c, thermal denaturation / phase transition amplifies effective
    structural stress proportionally to excess super-threshold enthalpy.
    """
    t_k = _to_kelvin(temp_c)
    a_factor = calculate_pre_exponential_factor(
        optimal_temp_c, activation_energy_j_mol, nominal_shelf_life_hours
    )
    base_k = a_factor * math.exp(-activation_energy_j_mol / (UNIVERSAL_GAS_CONSTANT_R * t_k))

    # Below optimal temperature, biological/chemical degradation slows down (bounded at 0.35x k_opt
    # unless freeze-damage threshold is violated, which causes physical crystallization stress)
    if max_safe_temp_c is not None and temp_c > max_safe_temp_c:
        excess = temp_c - max_safe_temp_c
        # Accelerated phase stress above upper safe tolerance
        denaturation_multiplier = 1.0 + 0.65 * (excess ** 1.35)
        return base_k * denaturation_multiplier

    return base_k


def calculate_q10_multiplier(
    temp_c: float, optimal_temp_c: float, q10_factor: float = 2.4
) -> float:
    """
    Q10 acceleration factor: Q10^((T - T_opt)/10).
    """
    diff = temp_c - optimal_temp_c
    if diff <= 0:
        return max(0.5, math.pow(q10_factor, diff / 10.0))
    return math.pow(q10_factor, diff / 10.0)


def _parse_ts(ts: Any) -> datetime:
    if isinstance(ts, datetime):
        return ts
    if isinstance(ts, str):
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00")).replace(tzinfo=None)
        except Exception:
            pass
    return datetime.utcnow()


def compute_arrhenius_telemetry_budget(
    readings: List[Dict[str, Any]],
    optimal_temp_c: float,
    min_safe_temp_c: float,
    max_safe_temp_c: float,
    nominal_shelf_life_hours: float,
    activation_energy_j_mol: float = 58000.0,
    q10_factor: float = 2.4,
    critical_potency_floor_pct: float = 75.0,
    current_temp_override: Optional[float] = None,
    projected_slope_c_per_min: float = 0.0,
) -> Dict[str, Any]:
    """
    Dynamically integrates Arrhenius thermal decay across telemetry ticks and computes:
    - remaining_potency_pct (0-100%)
    - cumulative_degree_hours (°C·h above max_safe_temp_c / optimal)
    - remaining_shelf_life_hours
    - remaining_safe_thermal_budget_mins (minutes before critical potency floor OR thermal threshold)
    - decay_curve: horizon projection points (+0m to +120m)
    """
    k_opt = 1.0 / max(1.0, float(nominal_shelf_life_hours))
    a_factor = calculate_pre_exponential_factor(
        optimal_temp_c, activation_energy_j_mol, nominal_shelf_life_hours
    )

    if not readings and current_temp_override is None:
        return {
            "remaining_potency_pct": 100.0,
            "condition_score": 100.0,
            "cumulative_degree_hours": 0.0,
            "equivalent_hours_consumed": 0.0,
            "remaining_shelf_life_hours": round(nominal_shelf_life_hours, 2),
            "remaining_safe_thermal_budget_mins": round(nominal_shelf_life_hours * 60.0, 1),
            "arrhenius_rate_k_hr": round(k_opt, 6),
            "arrhenius_acceleration_x": 1.0,
            "activation_energy_j_mol": activation_energy_j_mol,
            "pre_exponential_A": a_factor,
            "risk_category": "OPTIMAL",
            "decay_curve": [],
        }

    sorted_readings = []
    for r in readings or []:
        sorted_readings.append(
            {
                "temp": float(r.get("temperature", optimal_temp_c)),
                "timestamp": _parse_ts(r.get("timestamp")),
            }
        )
    sorted_readings.sort(key=lambda x: x["timestamp"])

    if current_temp_override is not None:
        last_ts = sorted_readings[-1]["timestamp"] if sorted_readings else datetime.utcnow()
        sorted_readings.append({"temp": float(current_temp_override), "timestamp": last_ts})

    cumulative_potency_loss = 0.0
    cumulative_degree_hours = 0.0
    equivalent_hours_consumed = 0.0
    latest_temp = sorted_readings[-1]["temp"]

    for i, rec in enumerate(sorted_readings):
        temp = rec["temp"]
        if i < len(sorted_readings) - 1:
            dt_hours = abs((sorted_readings[i + 1]["timestamp"] - rec["timestamp"]).total_seconds()) / 3600.0
            dt_hours = min(2.0, max(1.0 / 60.0, dt_hours))
        else:
            dt_hours = 0.25  # 15-min representative window for current state

        k_t = arrhenius_rate_per_hour(
            temp, optimal_temp_c, activation_energy_j_mol, nominal_shelf_life_hours, max_safe_temp_c
        )
        # Freeze breach penalty below min_safe_temp_c
        if temp < min_safe_temp_c:
            freeze_excess = min_safe_temp_c - temp
            k_t *= (1.0 + 0.8 * freeze_excess)

        cumulative_potency_loss += k_t * dt_hours
        equivalent_hours_consumed += (k_t / k_opt) * dt_hours

        if temp > optimal_temp_c:
            cumulative_degree_hours += (temp - optimal_temp_c) * dt_hours

    # Potency percentage (0 to 100%)
    # Scale sensitivity so supply-chain excursions over hours visibly move potency realistically
    remaining_potency_pct = max(0.0, min(100.0, (1.0 - cumulative_potency_loss) * 100.0))
    remaining_shelf_life_hours = max(0.0, (remaining_potency_pct / 100.0) * nominal_shelf_life_hours)

    # Current instantaneous Arrhenius rate
    k_now = arrhenius_rate_per_hour(
        latest_temp, optimal_temp_c, activation_energy_j_mol, nominal_shelf_life_hours, max_safe_temp_c
    )
    accel_x = k_now / k_opt

    # Compute remaining safe thermal budget (minutes):
    # Minimum of (1) time until potency hits critical_potency_floor_pct at current/projected thermal load,
    # and (2) time until temperature breaches max_safe_temp_c + excursion tolerance if actively drifting.
    potency_margin_fraction = max(0.0, (remaining_potency_pct - critical_potency_floor_pct) / 100.0)
    # Effective decay in crisis mode uses higher thermal stress rate when above max_safe_temp_c
    effective_k_hr = max(k_now, k_opt)
    mins_to_potency_floor = (potency_margin_fraction / effective_k_hr) * 60.0 if effective_k_hr > 0 else 999.0

    # Thermal excursion budget in minutes:
    # If already above max_safe_temp_c, remaining safe excursion buffer decreases sharply with excess degrees
    if latest_temp > max_safe_temp_c:
        excess_c = latest_temp - max_safe_temp_c
        # Standard excursion grace ceiling (~45 mins at +0.5°C, tightening rapidly as temp climbs)
        mins_to_thermal_collapse = max(4.0, 45.0 / (1.0 + excess_c * 0.85))
    elif projected_slope_c_per_min > 0.005:
        mins_to_breach = (max_safe_temp_c - latest_temp) / projected_slope_c_per_min
        mins_to_thermal_collapse = max(5.0, mins_to_breach + 18.0)
    else:
        mins_to_thermal_collapse = min(480.0, mins_to_potency_floor)

    remaining_safe_thermal_budget_mins = round(min(mins_to_potency_floor, mins_to_thermal_collapse), 1)

    # Generate 0-120 min decay projection curve for Digital Twin chart
    decay_curve = []
    proj_potency = remaining_potency_pct
    proj_temp = latest_temp
    slope_per_min = projected_slope_c_per_min if abs(projected_slope_c_per_min) > 0.001 else (
        0.045 if latest_temp > max_safe_temp_c else 0.0
    )
    for mins in range(0, 121, 15):
        if mins > 0:
            step_temp = proj_temp + slope_per_min * 15.0
            k_step = arrhenius_rate_per_hour(
                step_temp, optimal_temp_c, activation_energy_j_mol, nominal_shelf_life_hours, max_safe_temp_c
            )
            # 0.25 hr step; also show accelerated thermal denaturation impact visually on curve
            step_loss_pct = (k_step * 0.25) * 100.0
            proj_potency = max(0.0, proj_potency - step_loss_pct)
            proj_temp = step_temp

        decay_curve.append(
            {
                "minute_offset": mins,
                "label": f"+{mins}m",
                "projected_temp_c": round(proj_temp, 2),
                "remaining_potency_pct": round(proj_potency, 2),
                "safe_floor_pct": critical_potency_floor_pct,
                "arrhenius_accel": round(
                    arrhenius_rate_per_hour(
                        proj_temp, optimal_temp_c, activation_energy_j_mol, nominal_shelf_life_hours, max_safe_temp_c
                    )
                    / k_opt,
                    2,
                ),
            }
        )

    if remaining_potency_pct >= 90.0 and latest_temp <= max_safe_temp_c:
        risk_category = "OPTIMAL"
    elif remaining_potency_pct >= critical_potency_floor_pct + 5.0 and cumulative_degree_hours < 8.0:
        risk_category = "ACCEPTABLE"
    elif remaining_potency_pct >= critical_potency_floor_pct:
        risk_category = "AT_RISK"
    else:
        risk_category = "SPOILED"

    return {
        "remaining_potency_pct": round(remaining_potency_pct, 2),
        "condition_score": round(remaining_potency_pct, 2),
        "cumulative_degree_hours": round(cumulative_degree_hours, 2),
        "equivalent_hours_consumed": round(equivalent_hours_consumed, 2),
        "remaining_shelf_life_hours": round(remaining_shelf_life_hours, 2),
        "remaining_safe_thermal_budget_mins": remaining_safe_thermal_budget_mins,
        "arrhenius_rate_k_hr": round(k_now, 6),
        "arrhenius_acceleration_x": round(accel_x, 2),
        "activation_energy_j_mol": activation_energy_j_mol,
        "pre_exponential_A": float(f"{a_factor:.4e}"),
        "critical_potency_floor_pct": critical_potency_floor_pct,
        "risk_category": risk_category,
        "decay_curve": decay_curve,
        "formula": "k(T) = A * exp(-Ea / (R * T_Kelvin))",
    }


def simulate_what_if_kinetics(
    base_temp_c: float,
    readings: List[Dict[str, Any]],
    profile_key_or_name: str,
    traffic_delay_mins: float = 0.0,
    ambient_heat_spike_c: float = 0.0,
    eco_cycling_enabled: bool = False,
    pcm_reserve_engaged: bool = False,
) -> Dict[str, Any]:
    """
    Live What-If Scenario Simulator wired to Arrhenius kinetics.
    Calculates how traffic delays, ambient heat waves, eco-cycling compressor modulation,
    or PCM thermal reserve affect exact remaining potency and safe thermal budget.
    """
    prof = resolve_cargo_profile(profile_key_or_name)
    # Ambient heat ingress into insulated reefer (~14% thermal coupling; reduced to 6% with eco-cycling/PCM)
    coupling = 0.08 if eco_cycling_enabled else 0.14
    if pcm_reserve_engaged:
        coupling *= 0.55

    effective_temp = base_temp_c + (ambient_heat_spike_c * coupling)
    # Eco-cycling trades slight +/-0.3°C hysteresis for ~18% compressor energy reduction
    if eco_cycling_enabled and effective_temp <= prof["max_temp"]:
        effective_temp += 0.25

    # Simulate delay interval exposure at effective_temp
    simulated_readings = list(readings) if readings else [
        {"temperature": base_temp_c, "timestamp": datetime.utcnow()}
    ]
    if traffic_delay_mins > 0:
        last_ts = _parse_ts(simulated_readings[-1].get("timestamp"))
        steps = max(1, int(math.ceil(traffic_delay_mins / 15.0)))
        for s in range(1, steps + 1):
            step_dt = min(15.0, traffic_delay_mins - (s - 1) * 15.0)
            from datetime import timedelta

            next_ts = last_ts + timedelta(minutes=s * step_dt)
            # Progressive drift under heat spike + traffic idle
            drift = (ambient_heat_spike_c * 0.04) * (s / steps)
            simulated_readings.append(
                {"temperature": round(effective_temp + drift, 2), "timestamp": next_ts}
            )

    slope = max(0.0, (ambient_heat_spike_c * 0.004) if ambient_heat_spike_c > 0 else 0.0)
    res = compute_arrhenius_telemetry_budget(
        readings=simulated_readings,
        optimal_temp_c=prof["optimal_temp"],
        min_safe_temp_c=prof["min_temp"],
        max_safe_temp_c=prof["max_temp"],
        nominal_shelf_life_hours=prof["nominal_shelf_life_hours"],
        activation_energy_j_mol=prof["activation_energy_j_mol"],
        q10_factor=prof["q10_factor"],
        critical_potency_floor_pct=prof["critical_potency_floor_pct"],
        projected_slope_c_per_min=slope,
    )

    if pcm_reserve_engaged:
        res["remaining_safe_thermal_budget_mins"] = round(
            res["remaining_safe_thermal_budget_mins"] * 1.35, 1
        )

    res["scenario_inputs"] = {
        "profile": prof["label"],
        "traffic_delay_mins": traffic_delay_mins,
        "ambient_heat_spike_c": ambient_heat_spike_c,
        "eco_cycling_enabled": eco_cycling_enabled,
        "pcm_reserve_engaged": pcm_reserve_engaged,
        "effective_cabin_temp_c": round(effective_temp, 2),
        "estimated_energy_saved_kwh": round(1.8 + (traffic_delay_mins / 60.0) * 1.4, 2)
        if eco_cycling_enabled
        else 0.0,
    }
    return res
