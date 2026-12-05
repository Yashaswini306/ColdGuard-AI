from typing import List, Dict, Any, Optional
from datetime import datetime
from ml.kinetics import (
    compute_arrhenius_telemetry_budget,
    calculate_q10_multiplier,
    resolve_cargo_profile,
    simulate_what_if_kinetics,
)


class DPCBEngine:
    """
    Dynamic Product Condition Budget (DPCB) Engine.
    Backed by the deterministic Arrhenius kinetics engine (ml/kinetics.py):
        k(T) = A * exp(-Ea / (R * T_Kelvin))
    """

    @staticmethod
    def calculate_q10_decay_rate(
        current_temp: float, optimal_temp: float, q10_factor: float = 2.0
    ) -> float:
        return calculate_q10_multiplier(current_temp, optimal_temp, q10_factor)

    @classmethod
    def evaluate_condition_budget(
        cls,
        readings: List[Dict[str, Any]],
        optimal_temp: float,
        max_safe_temp: float,
        nominal_shelf_life_hours: float,
        q10_factor: float = 2.0,
        min_safe_temp: Optional[float] = None,
        product_name: Optional[str] = None,
        projected_slope_c_per_min: float = 0.0,
    ) -> Dict[str, Any]:
        """
        Calculates deterministic Arrhenius thermal decay across historical telemetry ticks.
        """
        prof = resolve_cargo_profile(product_name)
        eff_min = min_safe_temp if min_safe_temp is not None else prof["min_temp"]
        eff_ea = prof["activation_energy_j_mol"]
        eff_floor = prof["critical_potency_floor_pct"]

        res = compute_arrhenius_telemetry_budget(
            readings=readings,
            optimal_temp_c=optimal_temp,
            min_safe_temp_c=eff_min,
            max_safe_temp_c=max_safe_temp,
            nominal_shelf_life_hours=nominal_shelf_life_hours,
            activation_energy_j_mol=eff_ea,
            q10_factor=q10_factor,
            critical_potency_floor_pct=eff_floor,
            projected_slope_c_per_min=projected_slope_c_per_min,
        )
        res["q10_factor_applied"] = q10_factor
        res["shelf_life_consumed_pct"] = round(100.0 - res["remaining_potency_pct"], 2)
        res["proxy_disclaimer"] = (
            "Arrhenius & Q10 thermodynamic decay model (k = A·exp(-Ea/RT)) integrated over real telemetry ticks."
        )
        return res

    @classmethod
    def compare_isothermal_exposure(
        cls,
        shipment_a_readings: List[Dict[str, Any]],
        shipment_b_readings: List[Dict[str, Any]],
        current_temp: float,
        product_spec: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Demonstrates why two shipments currently at identical temperature possess
        distinct remaining potency budgets due to historical Arrhenius thermal accumulation.
        """
        opt_t = float(product_spec.get("optimal_temp", 1.0))
        min_t = float(product_spec.get("min_temp", 0.0))
        max_t = float(product_spec.get("max_temp", 4.0))
        nom_life = float(product_spec.get("shelf_life_hours", 168.0))
        q10 = float(product_spec.get("q10_factor", 2.2))
        name = product_spec.get("name", "Fresh Dairy")

        eval_a = cls.evaluate_condition_budget(
            shipment_a_readings, opt_t, max_t, nom_life, q10, min_safe_temp=min_t, product_name=name
        )
        eval_b = cls.evaluate_condition_budget(
            shipment_b_readings, opt_t, max_t, nom_life, q10, min_safe_temp=min_t, product_name=name
        )

        budget_diff = eval_a["remaining_shelf_life_hours"] - eval_b["remaining_shelf_life_hours"]
        hours_gap = abs(round(budget_diff, 2))

        narrative = (
            f"Both shipments currently read {current_temp:.1f}°C, but Shipment A retains {eval_a['remaining_potency_pct']}% "
            f"potency ({eval_a['remaining_shelf_life_hours']}h left) vs Shipment B at {eval_b['remaining_potency_pct']}% "
            f"potency ({eval_b['remaining_shelf_life_hours']}h left). "
            f"Shipment B accumulated {eval_b['cumulative_degree_hours']} °C·h of historical thermal abuse, "
            f"irreversibly consuming {hours_gap}h of shelf-life via Arrhenius acceleration (Ea={eval_b['activation_energy_j_mol']:.0f} J/mol)."
        )

        return {
            "current_instantaneous_temp": current_temp,
            "shipment_a": eval_a,
            "shipment_b": eval_b,
            "remaining_budget_gap_hours": hours_gap,
            "scientific_narrative": narrative,
        }

    @staticmethod
    def run_what_if(
        base_temp_c: float,
        readings: List[Dict[str, Any]],
        product_name_or_key: str,
        traffic_delay_mins: float = 0.0,
        ambient_heat_spike_c: float = 0.0,
        eco_cycling_enabled: bool = False,
        pcm_reserve_engaged: bool = False,
    ) -> Dict[str, Any]:
        return simulate_what_if_kinetics(
            base_temp_c=base_temp_c,
            readings=readings,
            profile_key_or_name=product_name_or_key,
            traffic_delay_mins=traffic_delay_mins,
            ambient_heat_spike_c=ambient_heat_spike_c,
            eco_cycling_enabled=eco_cycling_enabled,
            pcm_reserve_engaged=pcm_reserve_engaged,
        )
