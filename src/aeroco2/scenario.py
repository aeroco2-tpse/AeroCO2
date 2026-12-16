from aeroco2.calculations import adjust_component_masses, adjusted_oew, cabin_mass
from aeroco2.flight_model import simulate_flight


def compare_scenarios(baseline_config, components, flight, oew, payload, reserve,
                      mass_changes=None, config_changes=None):
    """Fly the same flight with the baseline cabin and an adjusted cabin.

    mass_changes:   {"economy_seat": -10}   economy seats are 10 % lighter
    config_changes: {"meal_trolleys": 25}   25 trolleys instead of the baseline number
    """
    aircraft = baseline_config.aircraft

    # 1. Adjusted cabin: a changed copy of the baseline
    adjusted_config = baseline_config.copy_with(**(config_changes or {}))
    adjusted_components = adjust_component_masses(components, mass_changes or {})

    # 2. Cabin mass and OEW
    baseline_cabin = cabin_mass(components, baseline_config)
    adjusted_cabin = cabin_mass(adjusted_components, adjusted_config)
    new_oew = adjusted_oew(oew, baseline_cabin, adjusted_cabin)

    # 3. Same flight, payload and reserve for both
    baseline = simulate_flight(aircraft, oew, flight, payload, reserve)
    adjusted = simulate_flight(aircraft, new_oew, flight, payload, reserve)

    # 4. Add the cabin results
    baseline.update(config=baseline_config, cabin_mass=baseline_cabin, oew=oew)
    adjusted.update(config=adjusted_config, cabin_mass=adjusted_cabin, oew=new_oew)

    return {
        "baseline": baseline,
        "adjusted": adjusted,
        "oew_saved": oew - new_oew,
        "fuel_saved": baseline["fuel_consumed"] - adjusted["fuel_consumed"],
        "co2_saved": baseline["co2_emissions"] - adjusted["co2_emissions"],
    }