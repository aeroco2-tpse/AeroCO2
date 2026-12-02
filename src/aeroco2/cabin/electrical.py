import pandas as pd

ETA_GEN = 0.83          # Table 3, Scholz et al. (VF generator)
SFC_P = 0.199           # Table 4, Scholz et al. (average)
KP_STAR = 0.0094        # Figure 5, Scholz et al.
SFC = 16e-6             # kg/(N·s), typical cruise
CO2_FACTOR = 3.16       # ICAO

PHASES = [
    {"name": "take-off", "fraction": 0.00625, "T_ratio": 1.0},
    {"name": "climb",    "fraction": 0.0625,  "T_ratio": 0.5},
    {"name": "cruise",   "fraction": 0.875,   "T_ratio": 0.2},
    {"name": "descent",  "fraction": 0.05,    "T_ratio": 0.1},
    {"name": "approach", "fraction": 0.00625, "T_ratio": 0.05},
]

#model a without traction
#model c with traction

def baseline_total_w(df: pd.DataFrame) -> pd.Series:
    return df["power"] * df["count"] * df["duty_cycle"]

def scenario_total_w(df: pd.DataFrame) -> pd.Series:
    new_power = df["power"] * (1 - df["reduction_factor"])
    return new_power * df["count"] * df["duty_cycle"]

def power_saving_kw(df: pd.DataFrame) -> pd.Series:
    return (baseline_total_w(df) - scenario_total_w(df)) / 1000

def fuel_model_a(power_saving_kw: float, flight_h: float) -> float:
    return (power_saving_kw / ETA_GEN) * SFC_P * flight_h

def fuel_model_c(power_saving_kw: float, flight_h: float,
                 phases=PHASES) -> float:
    p_w = (power_saving_kw * 1000) / ETA_GEN
    total = 0.0
    for ph in phases:
        mdot = KP_STAR * ph["T_ratio"] * SFC * p_w   # kg/s
        total += mdot * ph["fraction"] * flight_h * 3600
    return total

def co2_from_fuel(fuel_kg: float) -> float:
    return fuel_kg * CO2_FACTOR