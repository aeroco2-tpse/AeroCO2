"""Electrical load model based on Scholz et al. (2013).

References
----------
Scholz, D., Seresinhe, R., Staack, I., Lawson, C. (2013).
Fuel Consumption Due to Shaft Power Off-Takes from the Engine.
"""

import pandas as pd

# --- Model parameters (documented assumptions) ---
ETA_GEN = 0.83        # Generator efficiency, Scholz et al. Table 3 (VF generator)
SFC_P = 0.199         # kg/(kWh), Scholz et al. Table 4 (average)
KP_STAR = 0.0094      # N/W, Scholz et al. Figure 5
SFC = 16e-6           # kg/(N·s), typical cruise SFC
CO2_FACTOR = 3.16     # kg CO2 / kg fuel, ICAO

# Flight phase profile (fractions of total flight time)
PHASES = [
    {"name": "take-off", "fraction": 0.00625, "T_ratio": 1.0},
    {"name": "climb",    "fraction": 0.0625,  "T_ratio": 0.5},
    {"name": "cruise",   "fraction": 0.875,   "T_ratio": 0.2},
    {"name": "descent",  "fraction": 0.05,    "T_ratio": 0.1},
    {"name": "approach", "fraction": 0.00625, "T_ratio": 0.05},
]


def baseline_total_w(df: pd.DataFrame) -> pd.Series:
    """Baseline average electrical load per component (W)."""
    return df["power"] * df["count"] * df["duty_cycle"]


def scenario_total_w(df: pd.DataFrame) -> pd.Series:
    """Scenario average electrical load per component (W)."""
    new_power = df["power"] * (1 - df["reduction_factor"])
    return new_power * df["count"] * df["duty_cycle"]


def power_saving_kw(df: pd.DataFrame) -> pd.Series:
    """Power saving per component (kW)."""
    return (baseline_total_w(df) - scenario_total_w(df)) / 1000


def fuel_model_a(power_saving_kw: float, flight_h: float) -> float:
    """Fuel saving using Model A (SFC_P). Returns kg."""
    return (power_saving_kw / ETA_GEN) * SFC_P * flight_h


def fuel_model_c(power_saving_kw: float, flight_h: float,
                 phases: list[dict] = PHASES) -> float:
    """Fuel saving using Model C (k_p*, phase-resolved). Returns kg."""
    p_w = (power_saving_kw * 1000) / ETA_GEN
    total = 0.0
    for ph in phases:
        mdot = KP_STAR * ph["T_ratio"] * SFC * p_w  # kg/s
        total += mdot * ph["fraction"] * flight_h * 3600
    return total


def co2_from_fuel(fuel_kg: float) -> float:
    """Convert fuel mass to CO2 mass (kg)."""
    return fuel_kg * CO2_FACTOR