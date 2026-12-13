from pathlib import Path
import pandas as pd
import openap
from aeroco2.data_loader import load_flight_data
from aeroco2.data_loader import load_config
from aeroco2.data_loader import load_components
from aeroco2.cabin import adjust_component_masses
from aeroco2.cabin import cabin_mass

from aeroco2.scenario import simulate_flight
from aeroco2.config import CabinConfig

# ---- Paths -----
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent
DATA_DIR = PROJECT_ROOT/"data"

flight_data = load_flight_data(DATA_DIR/"reference_flights/flight_a319_opensky.csv")

baseline_flight = simulate_flight(
    airplane="A319",
    mass_takeoff_assumed=66000,
    flight_data=flight_data
)

reduced_flight = simulate_flight(
    airplane="A319",
    mass_takeoff_assumed=65000,
    flight_data=flight_data
)

print(baseline_flight["fuel_consumed"])
print(baseline_flight["co2_emissions"])

print(reduced_flight["fuel_consumed"])
print(reduced_flight["co2_emissions"])


reference = CabinConfig(
    aircraft="b789",
    first_seats=0, business_seats=30, premium_economy_seats=21, economy_seats=228,
    carpet_area_m2=230, cabin_lights=200, meal_trolleys=30,
    galley_chillers=5, water_boilers=6,
)
print(reference)               # CabinConfig(b789: F0 J30 W21 Y228, total 279)

edited = reference.copy_with(premium_economy_seats=0, economy_seats=250)
print(edited)                  # CabinConfig(b789: F0 J30 W0 Y250, total 280)


### call both csv components and config then caculate its cabin mass.
configs = load_config(DATA_DIR/"cabin_configurations.csv")
components = load_components(DATA_DIR/ "cabin_components.csv")

reference = configs["aeromexico"]
print(reference)


total = cabin_mass(components, reference)
print(f"Total cabin mass : {total:.1f} Kg")

### try the percentage changes
changes_inpercentages = {
    "carpet" : -30,
    "economy_seat" : -20,
}

adjusted_components = adjust_component_masses(components,changes_inpercentages)


total = cabin_mass(adjusted_components, reference)
print(f"Total cabin mass : {total:.1f} Kg")

