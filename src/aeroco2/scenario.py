import pandas as pd

from aeroco2.calculations import (adjust_component_masses, adjust_component_power,
                                  adjusted_oew, cabin_mass, cabin_power)
from aeroco2.flight_model import phase_times, simulate_flight
from aeroco2 import calculations

CO2_FACTOR = 3.16      # kg CO2 per kg fuel


def compare_scenarios(baseline_config, components, flight, oew, payload, reserve,
                      mass_changes=None, config_changes=None, power_changes=None):
    """Compare the baseline cabin with an adjusted cabin on the same flight."""
    aircraft = baseline_config.aircraft

    # 1. Adjusted cabin
    adjusted_config = baseline_config.copy_with(**(config_changes or {}))
    adjusted_components = adjust_component_masses(components, mass_changes or {})
    adjusted_components = adjust_component_power(adjusted_components, power_changes or {})

    # 2. Mass effect: two flights with different OEW
    baseline_cabin = cabin_mass(components, baseline_config)
    adjusted_cabin = cabin_mass(adjusted_components, adjusted_config)
    new_oew = adjusted_oew(oew, baseline_cabin, adjusted_cabin)

    baseline = simulate_flight(aircraft, oew, flight, payload, reserve)
    adjusted = simulate_flight(aircraft, new_oew, flight, payload, reserve)
    mass_fuel_saved = baseline["fuel_consumed"] - adjusted["fuel_consumed"]

    # 3. Power effect: saved kW -> saved fuel
    baseline_power = cabin_power(components, baseline_config)
    adjusted_power = cabin_power(adjusted_components, adjusted_config)
    power_fuel_saved = calculations.fuel_from_phases(baseline_power - adjusted_power, phase_times(flight))

    # 4. Add both effects
    fuel_saved = mass_fuel_saved + power_fuel_saved
    adjusted["fuel_consumed"] -= power_fuel_saved
    adjusted["co2_emissions"] -= power_fuel_saved * CO2_FACTOR

    baseline.update(config=baseline_config, cabin_mass=baseline_cabin, oew=oew,
                    power_kw=baseline_power)
    adjusted.update(config=adjusted_config, cabin_mass=adjusted_cabin, oew=new_oew,
                    power_kw=adjusted_power)

    return {
        "baseline": baseline,
        "adjusted": adjusted,
        "oew_saved": oew - new_oew,
        "mass_fuel_saved": mass_fuel_saved,
        "power_fuel_saved": power_fuel_saved,
        "fuel_saved": fuel_saved,
        "co2_saved": fuel_saved * CO2_FACTOR,
    }


def savings_per_component(baseline_config, components, flight, oew, payload, reserve,
                          mass_changes=None, power_changes=None):
    """Fuel and CO2 that each changed component saves on its own, in kg per flight.

    mass_changes, power_changes: component -> percent (negative = reduction).
    Changed quantities (config_changes in compare_scenarios) are ignored for now.
    Returns a DataFrame with one row per changed component, highest CO2 saving first.
    """
    aircraft = baseline_config.aircraft
    mass_changes = mass_changes or {}
    power_changes = power_changes or {}

    # 1. Check all changes before the slow simulations (raises ValueError)
    adjust_component_masses(components, mass_changes)
    adjust_component_power(components, power_changes)

    # 2. Baseline, the same for every component
    baseline_cabin = cabin_mass(components, baseline_config)
    baseline_power = cabin_power(components, baseline_config)
    times = phase_times(flight)
    baseline = simulate_flight(aircraft, oew, flight, payload, reserve)

    # 3. Change one component at a time
    rows = []
    for component in components["component"]:
        mass_change = mass_changes.get(component, 0)
        power_change = power_changes.get(component, 0)
        if mass_change == 0 and power_change == 0:
            continue

        mass_saved = mass_fuel_saved = power_fuel_saved = 0.0

        if mass_change != 0:
            adjusted = adjust_component_masses(components, {component: mass_change})
            adjusted_cabin = cabin_mass(adjusted, baseline_config)
            new_oew = adjusted_oew(oew, baseline_cabin, adjusted_cabin)
            flown = simulate_flight(aircraft, new_oew, flight, payload, reserve)
            mass_saved = baseline_cabin - adjusted_cabin
            mass_fuel_saved = baseline["fuel_consumed"] - flown["fuel_consumed"]

        if power_change != 0:
            adjusted = adjust_component_power(components, {component: power_change})
            power_saved = baseline_power - cabin_power(adjusted, baseline_config)
            power_fuel_saved = calculations.fuel_from_phases(power_saved, times)

        rows.append({
            "component": component,
            "mass_saved_kg": mass_saved,
            "mass_fuel_saved_kg": mass_fuel_saved,
            "power_fuel_saved_kg": power_fuel_saved,
            "co2_saved_kg": (mass_fuel_saved + power_fuel_saved) * CO2_FACTOR,
        })

    # 4. Fixed columns, so that an empty result has them too
    savings = pd.DataFrame(rows, columns=["component", "mass_saved_kg", "mass_fuel_saved_kg",
                                          "power_fuel_saved_kg", "co2_saved_kg"])
    return savings.sort_values("co2_saved_kg", ascending=False, ignore_index=True)
