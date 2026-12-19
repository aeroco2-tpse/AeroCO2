"""
Cabin mass, cabin power and conversion of saved power into saved fuel.

This module contains the calculations of AeroCO2 that need no flight
simulation:

* quantity and mass of every cabin component for a cabin configuration,
* what-if changes of component masses and powers (in percent),
* the operating empty weight (OEW) of an adjusted cabin,
* the average electrical power of the cabin, and
* the fuel that is saved when the cabin needs less electrical power.

The component table is the DataFrame from data/cabin_components.csv. The
columns used here are:

    component        name of the component, e.g. "economy_seat"
    count_basis      CabinConfig attribute the quantity is based on
    count_per_basis  components per unit of the count basis
    unit_mass        mass per component in kg (kg per m2 for the carpet)
    power            electrical power per component in W
    duty_cycle       share of the flight time the power is drawn, in percent
"""
import openap
import math

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Components that can only be installed as whole units. Their quantity is
# rounded up (e.g. 4.25 ovens become 5), see component_masses().
WHOLE_UNITS = {"oven"}

# The following constants convert cabin power into fuel. They are fixed values
# of the shaft power method (Scholz et al., 2013), not user inputs.

# Generator efficiency (-): 83 % of the engine shaft power becomes electrical power.
ETA_GEN = 0.83

# Shaft power factor kP* (N/W): thrust equivalent of the shaft power that is
# taken off the engines, as reference value. It is scaled per flight phase with T_RATIO.
KP_STAR = 0.0094

# Specific fuel consumption (kg/(N*s)): fuel mass flow per newton of thrust.
SFC = 16e-6

# Engine thrust in each flight phase relative to the take-off thrust (-), i.e.
# how hard the engines work. The values are assumptions.
T_RATIO = {"takeoff": 1.0, "climb": 0.5, "cruise": 0.2, "descent": 0.1, "landing": 0.05}


# ---------------------------------------------------------------------------
# OEW
# ---------------------------------------------------------------------------

def default_oew(aircraft):
    """
    Get the default operating empty weight (OEW) of an aircraft from OpenAP.

    The OEW is assumed to include the baseline cabin.

    Args:
        aircraft (str) : OpenAP aircraft type code, e.g. "b789"

    Returns:
        float: OEW in kg.
    """
    return openap.prop.aircraft(aircraft)["oew"]


def adjusted_oew(baseline_oew, baseline_cabin_kg, adjusted_cabin_kg):
    """
    Calculate the OEW after the cabin has been changed.

    The baseline OEW includes the baseline cabin, so the difference between
    the adjusted and the baseline cabin mass is added to it.

    Args:
        baseline_oew (float) : OEW including the baseline cabin in kg
        baseline_cabin_kg (float) : mass of the baseline cabin components in kg
        adjusted_cabin_kg (float) : mass of the adjusted cabin components in kg

    Returns:
        float: OEW including the adjusted cabin in kg.
    """
    return baseline_oew + adjusted_cabin_kg - baseline_cabin_kg


# ---------------------------------------------------------------------------
# Mass
# ---------------------------------------------------------------------------

def component_masses(components, config):
    """
    Calculate quantity and mass of every cabin component.

    For each component the quantity is count_per_basis multiplied by the value
    of the configuration attribute named in count_basis (e.g. "economy_seats"
    or "total_seats"). Components in WHOLE_UNITS are rounded up to whole
    units. The mass is quantity * unit_mass.

    Args:
        components (DataFrame) : component table with the columns component,
            count_basis, count_per_basis and unit_mass
        config (CabinConfig) : cabin configuration that provides the counts

    Returns:
        DataFrame: Copy of these four columns with the additional columns
            quantity and mass_kg. The input table is not modified.

    Raises:
        ValueError: If a count_basis is not an attribute of the configuration.
    """
    # Copy the selected columns so that the original DataFrame stays unchanged.
    table = components[["component", "count_basis", "count_per_basis", "unit_mass"]].copy()

    # Quantity of each component: count per basis * count of that basis in the cabin.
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
    """
    Scale the unit mass of selected components by a percentage.

    Args:
        components (DataFrame) : component table with the columns component
            and unit_mass
        changes (dict[str, float]) : change in percent per component name,
            e.g. {"economy_seat": -10} makes the economy seat 10 % lighter.
            Components that are not listed stay unchanged.

    Returns:
        DataFrame: Copy of the table with the adjusted unit_mass. The input
            table is not modified.

    Raises:
        ValueError: If a component is unknown or a change is below -100 %.
    """
    adjusted = components.copy()
    for component, percent in changes.items():
        if component not in adjusted["component"].values:
            raise ValueError(f"Unknown component: {component}")
        if percent < -100:
            raise ValueError(f"{component}: cannot reduce by more than 100 %")
        factor = 1 + percent/100        # e.g. -10 % -> factor 0.9
        row = adjusted["component"]==component
        adjusted.loc[row,"unit_mass"] = adjusted.loc [row,"unit_mass"] * factor
    return adjusted


def cabin_mass(components, cabinconfig):
    """
    Calculate the total mass of all cabin components.

    Args:
        components (DataFrame) : component table (see component_masses)
        cabinconfig (CabinConfig) : cabin configuration that provides the counts

    Returns:
        float: Total cabin mass in kg, the sum of mass_kg over all components.
    """
    table = component_masses(components, cabinconfig)
    return float(table["mass_kg"].sum())


# ---------------------------------------------------------------------------
# Power
# ---------------------------------------------------------------------------

def cabin_power (components, config, duty_column = "duty_cycle"):
    """
    Calculate the average electrical power drawn by the cabin.

    For each component the average power is quantity * power * duty cycle.
    Missing power or duty cycle values count as zero.

    Args:
        components (DataFrame) : component table with the columns power (W per
            component) and the duty cycle column, plus the columns that
            component_masses needs
        config (CabinConfig) : cabin configuration that provides the counts
        duty_column (str) : column with the duty cycle in percent. Use
            "duty_cycle_min" or "duty_cycle_max" for a low or a high case.

    Returns:
        float: Average cabin power in kW.
    """
    quantity = component_masses(components , config)["quantity"]
    power = components["power"].fillna(0)               # W per component

    duty = components[duty_column].fillna(0)/100        # percent -> share (0 to 1)
    return float ((quantity*power*duty).sum() / 1000)   # W -> kW

def adjust_component_power (components, changes: dict[str,float]):
    """
    Scale the power of selected components by a percentage.

    Args:
        components (DataFrame) : component table with the columns component
            and power
        changes (dict[str, float]) : change in percent per component name,
            e.g. {"oven": -20} lets the oven draw 20 % less power. Components
            that are not listed stay unchanged.

    Returns:
        DataFrame: Copy of the table with the adjusted power. The input table
            is not modified.

    Raises:
        ValueError: If a component is unknown or a change is below -100 %.
    """
    adjusted = components.copy()
    for component, percent in changes.items():
        if component not in adjusted["component"].values:
            raise ValueError(f"Unknown component: {component}")
        if percent < -100:
            raise ValueError(f"{component}: cannot reduce by more than 100%")
        factor = 1 + percent/100        # e.g. -20 % -> factor 0.8
        row = adjusted ["component"] == component
        adjusted.loc[row,"power"] = adjusted.loc [row,"power"] * factor

    return adjusted 


# ---------------------------------------------------------------------------
# Fuel from power
# ---------------------------------------------------------------------------

def fuel_from_phases(power_saving_kw, times):
    """
    Convert a saved electrical power into saved fuel.

    Uses the shaft power method of Scholz et al. (2013):
    fuel flow = kP* * thrust ratio * SFC * shaft power. The electrical power is
    first converted into shaft power with the generator efficiency ETA_GEN.
    The fuel flow of each flight phase is then multiplied by the time spent in
    that phase and all phases are added up.

    Args:
        power_saving_kw (float) : reduction of the average electrical cabin
            power in kW. It is negative if the adjusted cabin needs more power.
        times (dict[str, float]) : minutes per flight phase, as returned by
            flight_model.phase_times(). The keys must exist in T_RATIO.

    Returns:
        float: Fuel saved over the whole flight in kg (negative if more fuel is needed).
    """
    # Electrical power (kW -> W) divided by the generator efficiency gives the shaft power.
    p_w = power_saving_kw * 1000 / ETA_GEN                  # shaft power in W
    total = 0.0
    for phase, minutes in times.items():
        mdot = KP_STAR * T_RATIO[phase] * SFC * p_w         # fuel flow in kg/s during this phase
        total += mdot * minutes * 60                        # fuel in kg = kg/s * seconds
    return total

