from typing import List, Dict, Any, Optional
from datetime import datetime
import math

class DPCBEngine:
    """
    Dynamic Product Condition Budget (DPCB) Engine.
    Implements a biological kinetic degradation proxy using Arrhenius / Q10 principles.
    Note: Explicitly designated as an experimental thermal-exposure proxy for supply chain decision support.
    """

    @staticmethod
    def calculate_q10_decay_rate(current_temp: float, optimal_temp: float, q10_factor: float = 2.0) -> float:
        """
        Calculates the relative reaction rate acceleration relative to optimal setpoint:
        Rate_Multiplier = Q10 ** ((current_temp - optimal_temp) / 10.0)
        """
        temp_diff = current_temp - optimal_temp
        # If below or at optimal, degradation rate multiplier is 1.0 (or slightly less if safe chilling)
        if temp_diff <= 0:
            return 1.0
        return math.pow(q10_factor, temp_diff / 10.0)

    @classmethod
    def evaluate_condition_budget(
        cls,
        readings: List[Dict[str, Any]],
        optimal_temp: float,
        max_safe_temp: float,
        nominal_shelf_life_hours: float,
        q10_factor: float = 2.0
    ) -> Dict[str, Any]:
        """
        Calculates thermal exposure history and remaining condition budget across historical readings.
        """
        if not readings:
            return {
                "condition_score": 100.0,
                "cumulative_degree_hours": 0.0,
                "equivalent_hours_consumed": 0.0,
                "remaining_shelf_life_hours": nominal_shelf_life_hours,
                "shelf_life_consumed_pct": 0.0,
                "risk_category": "OPTIMAL",
                "proxy_disclaimer": "Experimental thermal-exposure proxy based on Arrhenius/Q10 kinetics."
            }

        # Sort readings chronologically
        sorted_readings = []
        for r in readings:
            ts = r.get("timestamp")
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except Exception:
                    ts = datetime.utcnow()
            elif not isinstance(ts, datetime):
                ts = datetime.utcnow()
            sorted_readings.append({
                "temp": float(r.get("temperature", optimal_temp)),
                "timestamp": ts
            })

        sorted_readings.sort(key=lambda x: x["timestamp"])

        cumulative_degree_hours = 0.0
        equivalent_hours_consumed = 0.0

        for i in range(len(sorted_readings)):
            temp = sorted_readings[i]["temp"]
            # Time delta to next reading, or fallback 15 mins for the latest reading
            if i < len(sorted_readings) - 1:
                dt_seconds = abs((sorted_readings[i + 1]["timestamp"] - sorted_readings[i]["timestamp"]).total_seconds())
                dt_hours = dt_seconds / 3600.0
            else:
                dt_hours = 0.25 # 15 minutes default interval

            # Bound dt_hours to reasonable interval (max 2 hours per step in case of gap)
            dt_hours = min(2.0, max(0.016, dt_hours))

            # Thermal exposure above optimal
            if temp > optimal_temp:
                degrees_above = temp - optimal_temp
                cumulative_degree_hours += degrees_above * dt_hours

            # Q10 kinetic acceleration
            decay_multiplier = cls.calculate_q10_decay_rate(temp, optimal_temp, q10_factor)
            equivalent_hours_consumed += dt_hours * decay_multiplier

        remaining_shelf_life_hours = max(0.0, nominal_shelf_life_hours - equivalent_hours_consumed)
        shelf_life_consumed_pct = min(100.0, (equivalent_hours_consumed / max(1.0, nominal_shelf_life_hours)) * 100.0)
        condition_score = max(0.0, min(100.0, (remaining_shelf_life_hours / max(1.0, nominal_shelf_life_hours)) * 100.0))

        # Risk categorization based on remaining condition
        if condition_score >= 85.0 and cumulative_degree_hours < 2.0:
            risk_category = "OPTIMAL"
        elif condition_score >= 70.0 and cumulative_degree_hours < 6.0:
            risk_category = "ACCEPTABLE"
        elif condition_score >= 40.0:
            risk_category = "AT_RISK"
        else:
            risk_category = "SPOILED"

        return {
            "condition_score": round(condition_score, 1),
            "cumulative_degree_hours": round(cumulative_degree_hours, 2),
            "equivalent_hours_consumed": round(equivalent_hours_consumed, 2),
            "remaining_shelf_life_hours": round(remaining_shelf_life_hours, 1),
            "shelf_life_consumed_pct": round(shelf_life_consumed_pct, 1),
            "risk_category": risk_category,
            "q10_factor_applied": q10_factor,
            "proxy_disclaimer": "Experimental thermal-exposure proxy based on Arrhenius/Q10 kinetics for logistics decision support."
        }

    @classmethod
    def compare_isothermal_exposure(
        cls,
        shipment_a_readings: List[Dict[str, Any]],
        shipment_b_readings: List[Dict[str, Any]],
        current_temp: float,
        product_spec: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Demonstrates why two shipments currently at identical temperature (e.g., both at 5°C)
        possess fundamentally distinct remaining shelf-life budgets due to historical thermal abuse.
        """
        opt_t = float(product_spec.get("optimal_temp", 1.0))
        max_t = float(product_spec.get("max_temp", 4.0))
        nom_life = float(product_spec.get("shelf_life_hours", 168.0))
        q10 = float(product_spec.get("q10_factor", 2.2))

        eval_a = cls.evaluate_condition_budget(shipment_a_readings, opt_t, max_t, nom_life, q10)
        eval_b = cls.evaluate_condition_budget(shipment_b_readings, opt_t, max_t, nom_life, q10)

        budget_diff = eval_a["remaining_shelf_life_hours"] - eval_b["remaining_shelf_life_hours"]
        hours_gap = abs(round(budget_diff, 1))

        narrative = (
            f"Both shipments currently read {current_temp:.1f}°C, but Shipment A has {eval_a['remaining_shelf_life_hours']}h "
            f"remaining ({eval_a['condition_score']}% budget) vs Shipment B with {eval_b['remaining_shelf_life_hours']}h "
            f"remaining ({eval_b['condition_score']}% budget). "
            f"Shipment B accumulated {eval_b['cumulative_degree_hours']} degree-hours of historical thermal abuse, "
            f"irreversibly consuming {hours_gap} additional equivalent shelf-life hours via Arrhenius enzyme acceleration."
        )

        return {
            "current_instantaneous_temp": current_temp,
            "shipment_a": eval_a,
            "shipment_b": eval_b,
            "remaining_budget_gap_hours": hours_gap,
            "scientific_narrative": narrative
        }
