
import pandas as pd
import openap
from aeroco2.flight_model import simulate_flight
from aeroco2.data_loader import load_flight_data
from aeroco2.calculations import calculate_new_weight, calculate_weight_saving, calculate_total_weight_saving
def compare_flight_scenarios(airplane: str, baseline_mass: float, flight_data: pd.DataFrame, selected_components: pd.DataFrame)-> dict:
    """
    Compare the baseline flight scenario with a reduced mass scenario.

    Args:
        airplane (str): The type of airplane.
        baseline_mass (float): The assumed takeoff mass in kg for the baseline scenario.
        flight_data (pd.DataFrame): The flight data for the simulation.
        selected_components (pd.DataFrame): DataFrame containing selected components and their weights.
    Returns:
        dict: A dictionary containing the results of both scenarios.
    """
    components = selected_components.to_dict(orient="records")
    # Calulate the total weight sacing
    weight_saving=calculate_total_weight_saving(components)

    #Calculate new aircraft mass
    new_mass = calculate_new_weight(baseline_mass, weight_saving)
    if new_mass <= 0:
        raise ValueError(f"New mass must be positive, got {new_mass}")

    #Simulate baseline
    baseline=simulate_flight(
        airplane=airplane,
        mass_takeoff_assumed=baseline_mass,
        flight_data=flight_data
    )

    #Simulate redced mass
    scenario=simulate_flight(
        airplane=airplane,
        mass_takeoff_assumed=new_mass,
        flight_data=flight_data
    )   
   
   #Calculate savigns
    fuel_saved=(baseline["fuel_consumed"] - scenario["fuel_consumed"])
    co2_saved=(baseline["co2_emissions"] - scenario["co2_emissions"])
    return {
        "baseline": baseline,
        "scenario": scenario,
        "weight_saving": weight_saving,
        "new_mass": new_mass,
        "baseline_mass": baseline_mass,
        "fuel_saved": fuel_saved,
        "co2_saved": co2_saved
    }


