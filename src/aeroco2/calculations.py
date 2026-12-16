import openap
import math

WHOLE_UNITS = {"oven"}

ETA_GEN = 0.83
KP_STAR = 0.0094
SFC = 16e-6
T_RATIO = {"takeoff": 1.0, "climb": 0.5, "cruise": 0.2, "descent": 0.1, "landing": 0.05}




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


### Power ----------------------------------
def cabin_power (components, config, duty_column = "duty_cycle"):
    """
        average electrical power of the cabin in KW.
    """
    quantity = component_masses(components , config)["quantity"]
    power = components["power"].fillna(0)

    duty = components[duty_column].fillna(0)/100
    return float ((quantity*power*duty).sum() / 1000)

# adjust the duty cycle
def adjust_component_power (components, changes: dict[str,float]):
    """
      takes components as pd.frame and changes as dict and return the adjusted data frame base on the changes.

    """
    adjusted = components.copy()
    for component, percent in changes.items():
        if component not in adjusted["component"].values:
            raise ValueError(f"Unknown component: {component}")
        if percent < -100:
            raise ValueError(f"{component}: cannot reduce by more than 100%")
        factor = 1 + percent/100
        row = adjusted ["component"] == component
        adjusted.loc[row,"power"] = adjusted.loc [row,"power"] * factor

    return adjusted 

# according to scholz et al. the fuel formula is:
# fuelflow = kP * SFC * shaft power
def fuel_from_phases(power_saving_kw, times):
    """Fuel saved in kg. times: minutes per phase from phase_times()."""
    p_w = power_saving_kw * 1000 / ETA_GEN                  # shaft power in W
    total = 0.0
    for phase, minutes in times.items():
        mdot = KP_STAR * T_RATIO[phase] * SFC * p_w         # kg/s
        total += mdot * minutes * 60
    return total

