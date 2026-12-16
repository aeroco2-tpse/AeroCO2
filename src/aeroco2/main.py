from pathlib import Path
import pandas as pd
import openap
import pprint
from aeroco2 import data_loader
from aeroco2 import calculations
from aeroco2 import cabin

# ---- Paths -----
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent
DATA_DIR = PROJECT_ROOT/"data"

cabin_configs = data_loader.load_config(DATA_DIR/"cabin_configurations.csv")
components = data_loader.load_components(DATA_DIR/"cabin_components.csv")

### custom the reference aircraft cabin configuration

### choose the reference aircraft cabin configuration
reference = cabin_configs["a319_air_canada"]
print(reference)

### calculate the reference aircraft cabin mass
reference_cabinmass = calculations.cabin_mass(components, reference)
print(f"cabin mass for reference aircraft = {reference_cabinmass} kg")

### use default oew or custom
reference_oew = calculations.default_oew(reference.aircraft)
print(f"OEW for reference aircraft = {reference_oew} kg")






