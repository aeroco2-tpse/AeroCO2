from pathlib import Path

import openap
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from aeroco2.cabin import CabinConfig
from aeroco2.calculations import (adjust_component_masses, adjust_component_power,
                                  component_masses, default_oew)
from aeroco2.flight_model import phase_times
from aeroco2.scenario import CO2_FACTOR, compare_scenarios, savings_per_component

DATA = Path(__file__).resolve().parents[2] / "data"
DUTY_CASES = {"Typical": "duty_cycle", "Low": "duty_cycle_min", "High": "duty_cycle_max"}

st.set_page_config(page_title="AeroCO2", layout="wide")


# helper function
@st.cache_data
def load_csv(name):
    return pd.read_csv(DATA / name)


@st.cache_data
def generate_flight(aircraft, cruise_km):
    generator = openap.FlightGenerator(ac=aircraft, use_synonym=True)
    return generator.complete(dt=10, range_cr=cruise_km * 1000)      # metres


def has_own_model(aircraft):
    """False if OpenAP has to use a similar aircraft instead."""
    try:
        openap.FlightGenerator(ac=aircraft)
        openap.FuelFlow(aircraft)
        return True
    except ValueError:
        return False


def label(name):
    return name.replace("_", " ").capitalize().replace("Ife", "IFE")


def component_overview(components, config):
    """Mass (kg) and average power (kW) of each component."""
    table = component_masses(components, config)
    power = components["power"].fillna(0) * components["duty_cycle"].fillna(0) / 100
    table["power_kw"] = table["quantity"] * power / 1000
    return table


def bar_chart(base, new, column, unit):
    """Baseline and adjusted values side by side for each component."""
    used = (base[column] > 0) | (new[column] > 0)
    chart = go.Figure()
    for name, table, color in [("Baseline", base, "#257de0"), ("Adjusted", new, "#f47230")]:
        chart.add_bar(name=name, y=table.loc[used, "component"].map(label),
                      x=table.loc[used, column], orientation="h", marker_color=color,
                      hovertemplate="%{y}: %{x:,.1f} " + unit)
    chart.update_layout(xaxis_title=unit, yaxis_autorange="reversed", height=420, margin_t=40,
                        legend=dict(orientation="h", y=1.02, yanchor="bottom"))
    return chart


def savings_chart(savings):
    """CO2 saved by each component, split into weight and power. Largest on top."""
    names = savings["component"].map(label)
    chart = go.Figure()
    for name, column, color in [("From weight", "mass_fuel_saved_kg", "#257de0"),
                                ("From power", "power_fuel_saved_kg", "#f47230")]:
        chart.add_bar(name=name, y=names, x=savings[column] * CO2_FACTOR, orientation="h",
                      marker_color=color, hovertemplate="%{y}: %{x:,.1f} kg")
    chart.update_layout(barmode="relative", xaxis_title="CO₂ saved per flight (kg)",
                        yaxis_autorange="reversed", margin_t=40,
                        legend=dict(orientation="h", y=1.02, yanchor="bottom"))
    return chart


configs = load_csv("cabin_configurations.csv")
components = load_csv("cabin_components.csv").copy()

#side bar for baseline
with st.sidebar:
    st.header("Baseline")
    types = sorted(configs["aircraft"].unique())
    aircraft = st.selectbox("Aircraft", types, index=types.index("b789"))
    options = configs[configs["aircraft"] == aircraft].set_index("config_id")

    source = st.radio("Cabin", ["Choose from list", "Enter my own"])
    row = options.loc[st.selectbox("Configuration", options.index)]
    values = {}
    for name in CabinConfig.COUNT_FIELDS:
        value = float(row[name]) if name == "carpet_area_m2" else int(row[name])
        if source == "Enter my own":
            value = st.number_input(label(name), min_value=type(value)(0), value=value)
        values[name] = value
    cabin = CabinConfig(aircraft, **values)

    oew = default_oew(aircraft)
    if st.radio("OEW", ["OpenAP default", "Enter my own"]) == "Enter my own":
        oew = st.number_input("OEW incl. baseline cabin (kg)", min_value=1000, value=oew, step=100)
    
    passengers = st.number_input("number Passengers", min_value=0, max_value=cabin.total_seats,
                                 value=cabin.total_seats)
    payload = st.number_input("Payload (kg)", min_value=0, value=cabin.total_seats * 100, step=100)
    reserve = st.number_input("Reserve fuel (kg)", min_value=0,
                              value=round(default_oew(aircraft) * 0.047 / 100) * 100, step=100)

    max_km = int(openap.prop.aircraft(aircraft)["cruise"].get("range", 3000))
    cruise_km = st.slider("Cruise distance (km)", 200, max_km, max_km // 200 * 100, step=100)
    flights = st.number_input("Flights per year", min_value=1, value=700)
    duty_case = st.radio("Duty cycles", list(DUTY_CASES), horizontal=True)

components["duty_cycle"] = components[DUTY_CASES[duty_case]]

# adjusted cabin domain
st.title("AeroCO2")
st.caption("How much fuel and CO₂ does a cabin change save?")

st.subheader("Adjusted cabin")
weight_tab, power_tab, quantity_tab = st.tabs(["Weight (%)", "Power (%)", "Quantities"])
mass_changes, power_changes, config_changes = {}, {}, {}

columns = weight_tab.columns(3)
for i, name in enumerate(components["component"]):
    unit_mass = components["unit_mass"].iloc[i]
    unit = components["unit_mass_unit"].iloc[i]
    text = f"{label(name)} ({unit_mass:g} {unit})"

    mass_changes[name] = columns[i % 3].slider(text, -50, 50, 0, key=f"mass_{name}")



# columns = power_tab.columns(3)
# for i, name in enumerate(components.loc[components["power"].notna(), "component"]):
#     power_changes[name] = columns[i % 3].slider(label(name), -50, 50, 0, key=f"power_{name}")

"""
    to put unit_power beside the label name
"""
columns = power_tab.columns(3)
powered = components[components["power"].notna()]
for i, name in enumerate(powered["component"]):
    text = f"{label(name)} ({powered['power'].iloc[i]:g} W)"
    power_changes[name] = columns[i % 3].slider(text, -50, 50, 0, key=f"power_{name}")



columns = quantity_tab.columns(3)
for i, (name, value) in enumerate(values.items()):
    config_changes[name] = columns[i % 3].number_input(
        label(name), min_value=type(value)(0), value=value, key=f"qty_{name}_{value}")

# do the calculation
flight = generate_flight(aircraft, cruise_km)
result = compare_scenarios(cabin, components, flight, oew, payload, reserve,
                           mass_changes, config_changes, power_changes)
baseline, adjusted = result["baseline"], result["adjusted"]

if max(baseline["takeoff_mass"], adjusted["takeoff_mass"]) > openap.prop.aircraft(aircraft)["mtow"]:
    st.error("Takeoff mass is above the maximum (MTOW). Reduce payload or distance.")
if not has_own_model(aircraft):
    st.info(f"OpenAP has no complete model for {aircraft} and uses a similar aircraft. "
            "Treat the results as rough.")
if adjusted["config"].total_seats != cabin.total_seats:
    st.info("The number of seats changed, but the payload stays the same.")

# show the results
st.subheader("Savings")
st.write("Compared with the baseline, this is how much lighter the adjusted cabin is, "
         "how much less electricity it uses, and how much less CO₂ it causes per flight, "
         "per passenger and per year for one aircraft.")
power_cut = baseline["power_kw"] - adjusted["power_kw"]
co2_per_passenger = f"{result['co2_saved'] / passengers:,.2f} kg" if passengers > 0 else "–"
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Weight cut", f"{result['oew_saved']:,.1f} kg")
c2.metric("Power cut", f"{power_cut:,.2f} kW")
c3.metric("CO₂ per flight", f"{result['co2_saved']:,.1f} kg")
c4.metric("CO₂ per passenger", co2_per_passenger)
c5.metric("CO₂ per year", f"{result['co2_saved'] * flights / 1000:,.1f} t")
st.write(f"From lower weight: **{result['mass_fuel_saved']:,.1f} kg** of fuel per flight. "
         f"From lower power: **{result['power_fuel_saved']:,.1f} kg**.")

st.subheader("Which component saves the most?")
st.write("CO₂ saved per flight by each changed component on its own.")
savings = savings_per_component(cabin, components, flight, oew, payload, reserve,
                                mass_changes, power_changes)
if savings.empty:
    st.info("Change a component's weight or power above to see what it saves on its own.")
else:
    st.plotly_chart(savings_chart(savings))
    st.caption("The bars can add up to slightly more or less than the total above, because "
               "fuel burn does not grow exactly in step with mass. "
               "Changed quantities are not included here.")

st.subheader("Baseline and adjusted")
rows = [
    ("Seats", baseline["config"].total_seats, adjusted["config"].total_seats),
    ("Cabin mass (kg)", baseline["cabin_mass"], adjusted["cabin_mass"]),
    ("Cabin power (kW)", baseline["power_kw"], adjusted["power_kw"]),
    ("OEW (kg)", baseline["oew"], adjusted["oew"]),
    ("Trip fuel (kg)", baseline["fuel_consumed"], adjusted["fuel_consumed"]),
    ("CO₂ (kg)", baseline["co2_emissions"], adjusted["co2_emissions"]),
    ("CO₂ (kg) per passenger",
     baseline["co2_emissions"] / passengers if passengers > 0 else float("nan"),
     adjusted["co2_emissions"] / passengers if passengers > 0 else float("nan")),
]
table = pd.DataFrame(rows, columns=["", "Baseline", "Adjusted"]).set_index("")
table["Change"] = table["Adjusted"] - table["Baseline"]
st.table(table.style.format("{:,.1f}", na_rep="–"))

# show charts
new_components = adjust_component_masses(components, mass_changes)
new_components = adjust_component_power(new_components, power_changes)
base_parts = component_overview(components, baseline["config"])
new_parts = component_overview(new_components, adjusted["config"])

left, right = st.columns(2)
left.subheader("Mass by component")
left.plotly_chart(bar_chart(base_parts, new_parts, "mass_kg", "kg"))
right.subheader("Average power by component")
right.plotly_chart(bar_chart(base_parts, new_parts, "power_kw", "kW"))

with st.expander("Flight details"):
    st.write(f"Distance: {flight['s'].max() / 1000:,.0f} km, "
             f"time: {flight['t'].max() / 3600:.1f} h")
    times = phase_times(flight)
    st.table(pd.DataFrame({"Phase": [label(p) for p in times],
                           "Minutes": [f"{m:.1f}" for m in times.values()]}).set_index("Phase"))