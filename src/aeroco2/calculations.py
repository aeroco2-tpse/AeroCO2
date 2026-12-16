import openap
import math
WHOLE_UNITS = {"oven"}

def default_oew(aircraft):
    """
        input : str aircraft type
        output : openap OEW
    """
    return openap.prop.aircraft(aircraft)["oew"]


def adjusted_oew(baseline_oew, baseline_cabin_kg, adjusted_cabin_kg):
    """
        get the OEW after adjusted it's cabin.
    """
    return baseline_oew + adjusted_cabin_kg - baseline_cabin_kg

def component_masses(components, config):
    table = components[["component", "count_basis", "count_per_basis", "unit_mass"]].copy()

    quantities = []
    for _, row in table.iterrows():
        attribute = row["count_basis"]
        if not hasattr(config, attribute):
            raise ValueError(f"Config has no attribute '{attribute}' for {row['component']}")
        quantity = row["count_per_basis"] * getattr(config, attribute)
        if row["component"] in WHOLE_UNITS:
            quantity = math.ceil(quantity)
        quantities.append(quantity)

    table["quantity"] = quantities
    table["mass_kg"] = table["quantity"] * table["unit_mass"]
    return table

def adjust_component_masses (components, changes :dict[str,float]):

    adjusted = components.copy()
    for component, percent in changes.items():
        if component not in adjusted["component"].values:
            raise ValueError(f"Unknown component: {component}")
        if percent < -100:
            raise ValueError(f"{component}: cannot reduce by more than 100 %")
        factor = 1 + percent/100
        row = adjusted["component"]==component
        adjusted.loc[row,"unit_mass"] = adjusted.loc [row,"unit_mass"] * factor
    return adjusted


def cabin_mass(components, cabinconfig):
    table = component_masses(components, cabinconfig)
    return float(table["mass_kg"].sum())