"""
Comparison of a baseline cabin with an adjusted cabin on the same flight.

A cabin change saves fuel in two ways, and compare_scenarios() adds both:

* Mass effect: lighter components lower the operating empty weight (OEW), so
  the aircraft burns less fuel. This is found by simulating the flight twice.
* Power effect: components that draw less electrical power relieve the
  engines, which is converted into fuel with the shaft power method.
"""
from aeroco2.calculations import (adjust_component_masses, adjust_component_power,
                                  adjusted_oew, cabin_mass, cabin_power)
from aeroco2.flight_model import phase_times, simulate_flight
from aeroco2 import calculations

# CO2 emitted per kg of burned fuel (ICAO value, in kg CO2 / kg fuel).
CO2_FACTOR = 3.16


def compare_scenarios(baseline_config, components, flight, oew, payload, reserve,
                      mass_changes=None, config_changes=None, power_changes=None):
    """
    Compare the baseline cabin with an adjusted cabin on the same flight.

    The adjusted cabin is created from the baseline by changing counts,
    component masses and component powers. Payload and reserve fuel are the
    same in both scenarios, even if the number of seats changes.

    Args:
        baseline_config (CabinConfig) : baseline cabin. Its aircraft type selects
            the OpenAP model for the simulation.
        components (DataFrame) : component table with mass, power and duty cycle
            of the baseline components (see calculations.component_masses).
        flight (DataFrame) : flight profile with the columns t, altitude,
            groundspeed and vertical_rate (see flight_model.simulate_flight).
        oew (float) : operating empty weight including the baseline cabin in kg
        payload (float) : payload in kg
        reserve (float) : reserve fuel in kg that is still on board at landing
        mass_changes (dict[str, float]) : change of the unit mass in percent per
            component, e.g. {"economy_seat": -10}. None means no change.
        config_changes (dict[str, float]) : new values for fields of the cabin
            configuration, e.g. {"economy_seats": 150}. None means no change.
        power_changes (dict[str, float]) : change of the power in percent per
            component, e.g. {"oven": -20}. None means no change.

    Returns:
        dict: Comparison result with the keys

            * "baseline" (dict): result of simulate_flight() for the baseline
              plus the keys "config", "cabin_mass" (kg), "oew" (kg) and "power_kw"
            * "adjusted" (dict): same as "baseline", for the adjusted cabin. Its
              "fuel_consumed" and "co2_emissions" already include the power effect.
            * "oew_saved" (float): OEW reduction in kg
            * "mass_fuel_saved" (float): fuel saved by the lower mass in kg
            * "power_fuel_saved" (float): fuel saved by the lower power in kg
            * "fuel_saved" (float): sum of both fuel savings in kg
            * "co2_saved" (float): CO2 saved in kg (fuel_saved * CO2_FACTOR)
    """
    aircraft = baseline_config.aircraft

    # Step 1: build the adjusted cabin from the requested changes.
    adjusted_config = baseline_config.copy_with(**(config_changes or {}))
    adjusted_components = adjust_component_masses(components, mass_changes or {})
    adjusted_components = adjust_component_power(adjusted_components, power_changes or {})

    # Step 2: mass effect. A different cabin mass changes the OEW, so the same
    # flight is simulated twice and the trip fuel of both runs is compared.
    baseline_cabin = cabin_mass(components, baseline_config)
    adjusted_cabin = cabin_mass(adjusted_components, adjusted_config)
    new_oew = adjusted_oew(oew, baseline_cabin, adjusted_cabin)

    baseline = simulate_flight(aircraft, oew, flight, payload, reserve)
    adjusted = simulate_flight(aircraft, new_oew, flight, payload, reserve)
    mass_fuel_saved = baseline["fuel_consumed"] - adjusted["fuel_consumed"]

    # Step 3: power effect. The saved electrical power (kW) is converted into
    # saved fuel (kg) with the time the aircraft spends in each flight phase.
    baseline_power = cabin_power(components, baseline_config)
    adjusted_power = cabin_power(adjusted_components, adjusted_config)
    power_fuel_saved = calculations.fuel_from_phases(baseline_power - adjusted_power, phase_times(flight))

    # Step 4: add both effects. The simulation only knows the mass effect, so
    # the power effect is subtracted from the adjusted result afterwards.
    fuel_saved = mass_fuel_saved + power_fuel_saved
    adjusted["fuel_consumed"] -= power_fuel_saved
    adjusted["co2_emissions"] -= power_fuel_saved * CO2_FACTOR

    # Step 5: attach the cabin data to both results for display.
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