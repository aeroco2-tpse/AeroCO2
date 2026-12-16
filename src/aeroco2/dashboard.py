from pathlib import Path

import openap
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from aeroco2.cabin import CabinConfig
from aeroco2.calculations import adjust_component_masses, component_masses, default_oew
from aeroco2.scenario import compare_scenarios

DATA = Path(__file__).resolve().parents[2] / "data"

st.set_page_config(page_title="AeroCO2", layout="wide")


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
    return name.replace("_", " ").capitalize()


configs = load_csv("cabin_configurations.csv")
components = load_csv("cabin_components.csv")

# ---------- 1. Baseline ----------
with st.sidebar:
    st.header("Baseline")
    types = sorted(configs["aircraft"].unique())
    aircraft = st.selectbox("Aircraft", types, index=types.index("b789"))
    options = configs[configs["aircraft"] == aircraft].set_index("config_id")

    source = st.radio("Cabin", ["Choose from list", "Enter my own"])
    row = options.loc[st.selectbox("Configuration", options.index)]
    values = {}
    for name in CabinConfig.COUNT_FIELDS:
        start = float(row[name]) if name == "carpet_area_m2" else int(row[name])
        if source == "Enter my own":
            start = st.number_input(label(name), min_value=type(start)(0), value=start)
        values[name] = start
    cabin = CabinConfig(aircraft, **values)

    oew = default_oew(aircraft)
    if st.radio("OEW", ["OpenAP default", "Enter my own"]) == "Enter my own":
        oew = st.number_input("OEW incl. baseline cabin (kg)", min_value=1000, value=oew, step=100)

    payload = st.number_input("Payload (kg)", min_value=0, value=cabin.total_seats * 100, step=100)
    reserve = st.number_input("Reserve fuel (kg)", min_value=0,
                              value=round(default_oew(aircraft) * 0.047 / 100) * 100, step=100)

    max_km = int(openap.prop.aircraft(aircraft)["cruise"].get("range", 3000))
    cruise_km = st.slider("Cruise distance (km)", 200, max_km, max_km // 200 * 100, step=100)
    flights = st.number_input("Flights per year", min_value=1, value=700)

# ---------- 2. Adjusted cabin ----------
st.title("AeroCO2: cabin weight comparison")

mass_changes, config_changes = {}, {}
compare = st.toggle("Compare with an adjusted cabin")
if compare:
    left, right = st.columns(2)
    with left.expander("Change component weight (%)", expanded=True):
        for name in components["component"]:
            mass_changes[name] = st.slider(label(name), -50, 50, 0, key=f"mass_{name}")
    with right.expander("Change quantities", expanded=True):
        for name, value in values.items():
            config_changes[name] = st.number_input(
                label(name), min_value=type(value)(0), value=value, key=f"qty_{name}_{value}")

# ---------- 3. Calculate ----------
flight = generate_flight(aircraft, cruise_km)
result = compare_scenarios(cabin, components, flight, oew, payload, reserve,
                           mass_changes, config_changes)
baseline, adjusted = result["baseline"], result["adjusted"]

# ---------- 4. Results ----------
if not has_own_model(aircraft):
    st.info(f"OpenAP has no complete model for {aircraft}, so it uses a similar aircraft. "
            "Treat these results as rough.")
if baseline["takeoff_mass"] > openap.prop.aircraft(aircraft)["mtow"]:
    st.error("Takeoff mass is above the maximum (MTOW). Reduce payload or distance.")

if not compare:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Trip fuel", f"{baseline['fuel_consumed']:,.0f} kg")
    c2.metric("CO₂", f"{baseline['co2_emissions']:,.0f} kg")
    c3.metric("Takeoff mass", f"{baseline['takeoff_mass']:,.0f} kg")
    c4.metric("Flight distance", f"{flight['s'].max() / 1000:,.0f} km")
    st.stop()

oew_change = adjusted["oew"] - baseline["oew"]
fuel_change = adjusted["fuel_consumed"] - baseline["fuel_consumed"]
co2_change = adjusted["co2_emissions"] - baseline["co2_emissions"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("OEW change", f"{oew_change:+,.0f} kg")
c2.metric("Fuel change per flight", f"{fuel_change:+,.0f} kg")
c3.metric("Fuel change per year", f"{fuel_change * flights / 1000:+,.1f} t")
c4.metric("CO₂ change per year", f"{co2_change * flights / 1000:+,.1f} t")

table = pd.DataFrame({
    name: {
        "Cabin mass (kg)": flown["cabin_mass"],
        "OEW (kg)": flown["oew"],
        "Takeoff mass (kg)": flown["takeoff_mass"],
        "Trip fuel (kg)": flown["fuel_consumed"],
        "CO₂ (kg)": flown["co2_emissions"],
    }
    for name, flown in [("Baseline", baseline), ("Adjusted", adjusted)]
})
table["Change"] = table["Adjusted"] - table["Baseline"]
st.dataframe(table.style.format("{:,.0f}"))

# ---------- 5. Charts ----------
left, right = st.columns(2)

base_parts = component_masses(components, baseline["config"])
new_parts = component_masses(adjust_component_masses(components, mass_changes), adjusted["config"])
bars = go.Figure()
for name, parts, color in [("Baseline", base_parts, "#257de0"), ("Adjusted", new_parts, "#f47230")]:
    bars.add_bar(name=name, y=parts["component"].map(label), x=parts["mass_kg"],
                 orientation="h", marker_color=color, hovertemplate="%{y}: %{x:,.0f} kg")
bars.update_layout(xaxis_title="Mass (kg)", yaxis_autorange="reversed", margin_t=10)
left.subheader("Mass by component")
left.plotly_chart(bars)

saved = (baseline["flight_data"]["fuel"] - adjusted["flight_data"]["fuel"]).cumsum()
line = go.Figure(go.Scatter(x=flight["t"] / 3600, y=saved, line_color="#257de0",
                            hovertemplate="%{x:.1f} h: %{y:,.0f} kg<extra></extra>"))
line.update_layout(xaxis_title="Time (h)", yaxis_title="Fuel saved so far (kg)", margin_t=10)
right.subheader("Fuel saved during the flight")
right.plotly_chart(line)