import openap
import math

WHOLE_UNITS = {"oven"}


### we need this for power consumption, these are fixed values that help turns cabin power into fuel
ETA_GEN = 0.83      #generator efficiency : 83% from the shaft power become efficiency
KP_STAR = 0.0094    #shaft power factor in N/W
SFC = 16e-6         # Fuel per newton of thrust in Kg(Ns)
T_RATIO = {"takeoff": 1.0, "climb": 0.5, "cruise": 0.2, "descent": 0.1, "landing": 0.05} #how hard the egines are working in each phase




def default_oew(aircraft):
    """ get the aircraft's OEW from openap"""
    return openap.prop.aircraft(aircraft)["oew"]


def adjusted_oew(baseline_oew, baseline_cabin_kg, adjusted_cabin_kg):
    """
        get the OEW after adjusted it's cabin.
    """
    return baseline_oew + adjusted_cabin_kg - baseline_cabin_kg

def component_masses(components, config):
    """create and return a new dataframe where attribute mass_kg and quantity are added. mass_kg is quantity * unit_mass
    args:
        cabin_components.csv, Cabinconfig class instance
    returns:
        a new dataframe that has mass_kg and quantity init.
    """
    #copy these columns so the original dataframe remains unchanged.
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
    """return adjusted unit_mass in a datafram
    """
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
    """ to calculate the whole cabin_components mass with given its configuration
    args:
        take cabin_components.csv, and Cabinconfig instaces
    returns:
        give out the sum of mass_kg column, which is its total mass for cabin components.
    """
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
    """Fuel saved in kg. times: minutes per phase from phase_times().
    args:
        take power and phase_times()
    returns:
        give out the sum of fuel used.
    """
    p_w = power_saving_kw * 1000 / ETA_GEN                  # shaft power in W
    total = 0.0
    for phase, minutes in times.items():
        mdot = KP_STAR * T_RATIO[phase] * SFC * p_w         # kg/s
        total += mdot * minutes * 60
    return total

