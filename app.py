import streamlit as st
import plotly.graph_objects as go

from aeroco2.data_loader import (
    load_components,
    load_config,
    load_flight_data,
    prepare_components_for_config,
)
from aeroco2.scenario import compare_flight_scenarios


st.set_page_config(page_title="AeroCO2", layout="wide")

st.title("AeroCO2")
st.caption("Aircraft cabin optimization")


# Load data
components = load_components("data/cabin_components_787-9_scope.csv")
configurations = load_config("data/cabin_configurations_787-9.csv")
flight_data = load_flight_data("data/reference_flights/flight_a319_opensky.csv")


# Configuration
st.subheader("Cabin configuration")

sel_config = st.radio("Configuration",["dual_class", "all_economy"],horizontal=True,
)

selected_configuration = configurations[configurations["config_id"] == sel_config].iloc[0]

selected_components = prepare_components_for_config(components, selected_configuration)


# Component adjustments
st.subheader("Component adjustments")

power_components = ["ife_seat_display","oven","galley_chiller","water_boiler","cabin_lighting",]

selected_components["reduction_percent"] = 0
selected_components["power_reduction_percent"] = 0

weight_col, power_col = st.columns(2)

with weight_col:
    st.markdown("**Weight reduction**")

    for index, row in selected_components.iterrows():
        selected_components.loc[index, "reduction_percent"] = st.slider(
            row["component"],
            0, 100, 0,
            format="%d%%",
            key=f"weight_{row['component']}",
        )

with power_col:
    st.markdown("**Power reduction**")

    for index, row in selected_components.iterrows():
        if row["component"] in power_components:
            selected_components.loc[index, "power_reduction_percent"] = st.slider(
                row["component"],
                0, 100, 0,
                format="%d%%",
                key=f"power_{row['component']}",
            )


# Comparison chart
def comparison_chart(title, baseline, optimized, unit, padding):
    fig = go.Figure([
        go.Bar(
            x=["Baseline", "Optimized"],
            y=[baseline, optimized],
            text=[f"{baseline:,.0f}", f"{optimized:,.0f}"],
            textposition="outside",
            marker_color=["#A1A1AA", "#16A34A"],
        )
    ])

    fig.update_layout(
        title=title,
        template="plotly_white",
        showlegend=False,
        height=350,
        margin=dict(t=50, b=10, l=10, r=10),
        yaxis_title=f"{unit} (truncated axis)",
    )

    fig.update_yaxes(
        range=[
            max(0, min(baseline, optimized) - padding),
            max(baseline, optimized) + padding,
        ]
    )

    return fig


# Calculate scenario
st.divider()

if st.button("Calculate scenario", type="primary"):
    result = compare_flight_scenarios(
        "A319", 66000, flight_data, selected_components
    )

    baseline_weight = result["baseline_mass"]
    optimized_weight = result["new_mass"]
    baseline_co2 = result["baseline"]["co2_emissions"]
    optimized_co2 = result["scenario"]["co2_emissions"]

    weight_saved = baseline_weight - optimized_weight
    co2_saved = baseline_co2 - optimized_co2

    st.subheader("Results")

    col1, col2 = st.columns(2)

    col1.metric(
        "Weight saved",
        f"{weight_saved:,.0f} kg",
        f"{weight_saved / baseline_weight * 100:.2f}%",
    )

    col2.metric(
        "CO₂ saved",
        f"{co2_saved:,.0f} kg",
        f"{co2_saved / baseline_co2 * 100:.2f}%",
    )

    col1, col2 = st.columns(2)

    col1.plotly_chart(
        comparison_chart(
            "Aircraft weight", baseline_weight, optimized_weight, "kg", 500
        ),
        use_container_width=True,
    )

    col2.plotly_chart(
        comparison_chart(
            "CO₂ emissions", baseline_co2, optimized_co2, "kg", 100
        ),
        use_container_width=True,
    )
