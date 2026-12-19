"""
Streamlit dashboard of AeroCO2.

The dashboard shows how much fuel and CO2 per flight a change of the aircraft
cabin saves. Streamlit runs this script from top to bottom every time an input
changes, so everything below is recalculated on each interaction. The page is
built in these steps:

1. Helper functions and input data.
2. Sidebar: baseline cabin, OEW, payload, reserve fuel, cruise distance,
   flights per year and duty cycle case.
3. Main page: changes of component weights, powers and quantities (adjusted cabin).
4. Calculation: simulate the baseline and the adjusted flight
   (see aeroco2.scenario.compare_scenarios).
5. Results: savings per flight and per year, comparison table, charts per
   component and flight details.

Start it from the project root with:

    streamlit run src/aeroco2/app.py
"""
from pathlib import Path

import openap
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from aeroco2.cabin import CabinConfig
from aeroco2.calculations import (adjust_component_masses, adjust_component_power,
                                  component_masses, default_oew)
from aeroco2.flight_model import phase_times
from aeroco2.scenario import compare_scenarios

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Folder with the input CSV files (<project root>/data).
DATA = Path(__file__).resolve().parents[2] / "data"

# Duty cycle cases: label in the sidebar -> column in cabin_components.csv.
# The duty cycle is the share of the flight time in which a component draws power.
DUTY_CASES = {"Typical": "duty_cycle", "Low": "duty_cycle_min", "High": "duty_cycle_max"}

# Must be the first Streamlit command of the script.
st.set_page_config(page_title="AeroCO2", layout="wide")


# ---------------------------------------------------------------------------
# 1. Helper functions
# ---------------------------------------------------------------------------

@st.cache_data
def load_csv(name):
    """
    Load a CSV file from the data folder.

    The result is cached by Streamlit, so each file is read only once.

    Args:
        name (str) : file name inside the data folder, e.g. "cabin_components.csv"

    Returns:
        DataFrame: Content of the CSV file.
    """
    return pd.read_csv(DATA / name)


@st.cache_data
def generate_flight(aircraft, cruise_km):
    """
    Generate a flight profile from take-off to landing with OpenAP.

    The flight has a time step of 10 s. Climb and descent are added to the
    requested cruise distance. If OpenAP has no own model for the aircraft, a
    similar aircraft is used. The result is cached by Streamlit.

    Args:
        aircraft (str) : OpenAP aircraft type code, e.g. "b789"
        cruise_km (float) : distance flown in cruise, in km

    Returns:
        DataFrame: Flight profile with the columns t (s), s (m), altitude (ft),
            groundspeed (kt) and vertical_rate (ft/min), among others.
    """
    generator = openap.FlightGenerator(ac=aircraft, use_synonym=True)
    return generator.complete(dt=10, range_cr=cruise_km * 1000)      # metres


def has_own_model(aircraft):
    """
    Check whether OpenAP has its own model for an aircraft type.

    Args:
        aircraft (str) : OpenAP aircraft type code, e.g. "b789"

    Returns:
        bool: True if OpenAP has a complete flight and fuel flow model for the
            aircraft. False if OpenAP has to use a similar aircraft instead.
    """
    try:
        openap.FlightGenerator(ac=aircraft)
        openap.FuelFlow(aircraft)
        return True
    except ValueError:
        return False


def label(name):
    """
    Turn a field or component name into a readable label.

    Underscores become spaces, the first letter is capitalised and "ife" is
    written as "IFE", e.g. "ife_seat_display" becomes "IFE seat display".

    Args:
        name (str) : name in snake_case, e.g. "economy_seats"

    Returns:
        str: Readable label, e.g. "Economy seats".
    """
    return name.replace("_", " ").capitalize().replace("Ife", "IFE")


def component_overview(components, config):
    """
    Calculate mass and average power of each component.

    Args:
        components (DataFrame) : component table with the columns needed by
            calculations.component_masses, plus power (W) and duty_cycle (%)
        config (CabinConfig) : cabin configuration that provides the counts

    Returns:
        DataFrame: Result of calculations.component_masses with the additional
            column power_kw, the average power of all units of the component in kW.
    """
    table = component_masses(components, config)
    power = components["power"].fillna(0) * components["duty_cycle"].fillna(0) / 100    # W per unit
    table["power_kw"] = table["quantity"] * power / 1000
    return table


def bar_chart(base, new, column, unit):
    """
    Draw baseline and adjusted values side by side for each component.

    Components whose value is zero in both cabins are left out.

    Args:
        base (DataFrame) : component overview of the baseline cabin
        new (DataFrame) : component overview of the adjusted cabin, with the
            same components in the same order as base
        column (str) : column to plot, e.g. "mass_kg" or "power_kw"
        unit (str) : unit shown on the axis and in the hover text, e.g. "kg"

    Returns:
        go.Figure: Horizontal grouped bar chart (Baseline in blue, Adjusted in orange).
    """
    # Show only components that have a value above zero in at least one cabin.
    used = (base[column] > 0) | (new[column] > 0)
    chart = go.Figure()
    for name, table, color in [("Baseline", base, "#257de0"), ("Adjusted", new, "#f47230")]:
        chart.add_bar(name=name, y=table.loc[used, "component"].map(label),
                      x=table.loc[used, column], orientation="h", marker_color=color,
                      hovertemplate="%{y}: %{x:,.1f} " + unit)
    chart.update_layout(xaxis_title=unit, yaxis_autorange="reversed", height=420, margin_t=40,
                        legend=dict(orientation="h", y=1.02, yanchor="bottom"))
    return chart


# ---------------------------------------------------------------------------
# 2. Input data
# ---------------------------------------------------------------------------

# Cabin layouts per airline, and the component table (mass, power, duty cycle).
configs = load_csv("cabin_configurations.csv")
# Work on a copy, because the duty_cycle column is overwritten further below.
components = load_csv("cabin_components.csv").copy()


# ---------------------------------------------------------------------------
# 3. Sidebar: baseline cabin and flight
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Baseline")

    # Aircraft type. The default is the Boeing 787-9 (b789), the reference aircraft.
    types = sorted(configs["aircraft"].unique())
    aircraft = st.selectbox("Aircraft", types, index=types.index("b789"))
    # Cabin layouts that exist for this aircraft, indexed by config_id.
    options = configs[configs["aircraft"] == aircraft].set_index("config_id")

    # Cabin: use a layout from the list, or edit its counts by hand.
    source = st.radio("Cabin", ["Choose from list", "Enter my own"])
    row = options.loc[st.selectbox("Configuration", options.index)]
    values = {}
    for name in CabinConfig.COUNT_FIELDS:
        # The carpet area is a float (m2), all other counts are integers.
        value = float(row[name]) if name == "carpet_area_m2" else int(row[name])
        if source == "Enter my own":
            # Input field that starts at the value of the chosen layout.
            value = st.number_input(label(name), min_value=type(value)(0), value=value)
        values[name] = value
    cabin = CabinConfig(aircraft, **values)

    # OEW in kg: use the OpenAP default or enter an own value (incl. baseline cabin).
    oew = default_oew(aircraft)
    if st.radio("OEW", ["OpenAP default", "Enter my own"]) == "Enter my own":
        oew = st.number_input("OEW incl. baseline cabin (kg)", min_value=1000, value=oew, step=100)

    # Passengers are only used for the "CO2 per passenger" row of the result table.
    passengers = st.number_input("number Passengers", min_value=0, max_value=cabin.total_seats,
                                 value=cabin.total_seats)
    # Payload in kg. The default is 100 kg per seat.
    payload = st.number_input("Payload (kg)", min_value=0, value=cabin.total_seats * 100, step=100)
    # Reserve fuel in kg. The default is 4.7 % of the OpenAP OEW, rounded to 100 kg.
    reserve = st.number_input("Reserve fuel (kg)", min_value=0,
                              value=round(default_oew(aircraft) * 0.047 / 100) * 100, step=100)

    # Cruise distance in km. The maximum is the cruise range from OpenAP (3000 km if
    # it has none). The default is about half of the maximum, rounded to 100 km.
    max_km = int(openap.prop.aircraft(aircraft)["cruise"].get("range", 3000))
    cruise_km = st.slider("Cruise distance (km)", 200, max_km, max_km // 200 * 100, step=100)
    # Flights per year, only used to scale the savings from one flight to a year.
    flights = st.number_input("Flights per year", min_value=1, value=700)
    # Duty cycle case: low, typical or high power use of the components.
    duty_case = st.radio("Duty cycles", list(DUTY_CASES), horizontal=True)

# Use the duty cycle of the chosen case in all following calculations.
components["duty_cycle"] = components[DUTY_CASES[duty_case]]


# ---------------------------------------------------------------------------
# 4. Main page: adjusted cabin
# ---------------------------------------------------------------------------

st.title("AeroCO2")
st.caption("How much fuel and CO₂ does a cabin change save?")

st.subheader("Adjusted cabin")
weight_tab, power_tab, quantity_tab = st.tabs(["Weight (%)", "Power (%)", "Quantities"])
# Changes entered by the user: percent per component name for mass and power,
# new counts per CabinConfig field for the quantities.
mass_changes, power_changes, config_changes = {}, {}, {}

# Weight tab: one slider per component (-50 % to +50 % of its unit mass), laid
# out in three columns. The label shows the unit mass, e.g. "Economy seat (12 kg)".
columns = weight_tab.columns(3)
for i, name in enumerate(components["component"]):
    unit_mass = components["unit_mass"].iloc[i]
    unit = components["unit_mass_unit"].iloc[i]
    text = f"{label(name)} ({unit_mass:g} {unit})"

    mass_changes[name] = columns[i % 3].slider(text, -50, 50, 0, key=f"mass_{name}")



# columns = power_tab.columns(3)
# for i, name in enumerate(components.loc[components["power"].notna(), "component"]):
#     power_changes[name] = columns[i % 3].slider(label(name), -50, 50, 0, key=f"power_{name}")

# Power tab: like the weight tab, but only for components that use electrical
# power. The label shows the power per unit, e.g. "Oven (2000 W)".
columns = power_tab.columns(3)
powered = components[components["power"].notna()]
for i, name in enumerate(powered["component"]):
    text = f"{label(name)} ({powered['power'].iloc[i]:g} W)"
    power_changes[name] = columns[i % 3].slider(text, -50, 50, 0, key=f"power_{name}")



# Quantities tab: one input per cabin count (seats, lights, trolleys, ...), starting
# at the baseline value. The baseline value is part of the key, so that the input
# resets when the baseline cabin changes.
columns = quantity_tab.columns(3)
for i, (name, value) in enumerate(values.items()):
    config_changes[name] = columns[i % 3].number_input(
        label(name), min_value=type(value)(0), value=value, key=f"qty_{name}_{value}")


# ---------------------------------------------------------------------------
# 5. Calculation
# ---------------------------------------------------------------------------

# Generate the flight once and compare baseline and adjusted cabin on it.
flight = generate_flight(aircraft, cruise_km)
result = compare_scenarios(cabin, components, flight, oew, payload, reserve,
                           mass_changes, config_changes, power_changes)
baseline, adjusted = result["baseline"], result["adjusted"]

# Warnings and hints for the user.
# The take-off mass of one of the cabins is above the maximum take-off mass (MTOW).
if max(baseline["takeoff_mass"], adjusted["takeoff_mass"]) > openap.prop.aircraft(aircraft)["mtow"]:
    st.error("Takeoff mass is above the maximum (MTOW). Reduce payload or distance.")
# OpenAP has no own model for this aircraft, so the results are only rough.
if not has_own_model(aircraft):
    st.info(f"OpenAP has no complete model for {aircraft} and uses a similar aircraft. "
            "Treat the results as rough.")
# The payload does not follow a change of the seat count.
if adjusted["config"].total_seats != cabin.total_seats:
    st.info("The number of seats changed, but the payload stays the same.")


# ---------------------------------------------------------------------------
# 6. Results
# ---------------------------------------------------------------------------

# Key figures: savings per flight, and scaled to a year (kg -> t).
st.subheader("Savings")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Fuel per flight", f"{result['fuel_saved']:,.1f} kg")
c2.metric("CO₂ per flight", f"{result['co2_saved']:,.1f} kg")
c3.metric("Fuel per year", f"{result['fuel_saved'] * flights / 1000:,.1f} t")
c4.metric("CO₂ per year", f"{result['co2_saved'] * flights / 1000:,.1f} t")
# Fuel saving per flight, split into its two causes.
st.write(f"From lower weight: **{result['mass_fuel_saved']:,.1f} kg** of fuel per flight. "
         f"From lower power: **{result['power_fuel_saved']:,.1f} kg**.")

# Comparison table: one row per quantity with the baseline value, the adjusted
# value and their difference.
st.subheader("Baseline and adjusted")
rows = [
    ("Seats", baseline["config"].total_seats, adjusted["config"].total_seats),
    ("Cabin mass (kg)", baseline["cabin_mass"], adjusted["cabin_mass"]),
    ("Cabin power (kW)", baseline["power_kw"], adjusted["power_kw"]),
    ("OEW (kg)", baseline["oew"], adjusted["oew"]),
    ("Trip fuel (kg)", baseline["fuel_consumed"], adjusted["fuel_consumed"]),
    ("CO₂ (kg)", baseline["co2_emissions"], adjusted["co2_emissions"]),
    ("CO₂ (kg) per passenger", baseline["co2_emissions"] / passengers, adjusted["co2_emissions"]/passengers),
]
table = pd.DataFrame(rows, columns=["", "Baseline", "Adjusted"]).set_index("")
table["Change"] = table["Adjusted"] - table["Baseline"]
st.table(table.style.format("{:,.1f}"))

# Charts: apply the same changes to the component table to get mass and power
# per component for the adjusted cabin, then compare with the baseline.
new_components = adjust_component_masses(components, mass_changes)
new_components = adjust_component_power(new_components, power_changes)
base_parts = component_overview(components, baseline["config"])
new_parts = component_overview(new_components, adjusted["config"])

left, right = st.columns(2)
left.subheader("Mass by component")
left.plotly_chart(bar_chart(base_parts, new_parts, "mass_kg", "kg"))
right.subheader("Average power by component")
right.plotly_chart(bar_chart(base_parts, new_parts, "power_kw", "kW"))

# Flight details: distance (s in m) and duration (t in s) of the generated
# flight, and the minutes spent in each flight phase.
with st.expander("Flight details"):
    st.write(f"Distance: {flight['s'].max() / 1000:,.0f} km, "
             f"time: {flight['t'].max() / 3600:.1f} h")
    times = phase_times(flight)
    st.table(pd.DataFrame({"Phase": [label(p) for p in times],
                           "Minutes": [f"{m:.1f}" for m in times.values()]}).set_index("Phase"))