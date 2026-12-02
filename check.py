from aeroco2.cabin.loader import load_cabin_components
from aeroco2.cabin.electrical import power_saving_kw, fuel_model_a, fuel_model_c, co2_from_fuel

df = load_cabin_components("data/cabin_components_787-9_scope.csv")
"!!!10 percent for example!!!!"
df["reduction_factor"] = 0.10

dP = power_saving_kw(df).sum()
print(f"Energie savings: {dP:.4f} kW")
print(f"Model A without traction: {co2_from_fuel(fuel_model_a(dP, 8.0)):.3f} kg CO2")
print(f"Model C with traction: {co2_from_fuel(fuel_model_c(dP, 8.0)):.3f} kg CO2")