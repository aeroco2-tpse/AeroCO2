"""
Flight simulation with OpenAP and detection of the flight phases.

simulate_flight() calculates fuel burn and CO2 emissions of one flight, and
phase_times() splits the same flight into take-off, climb, cruise, descent and
landing. Both functions work on a flight profile DataFrame, e.g. from
openap.FlightGenerator, with these columns:

    t              time since the start in s
    altitude       altitude in ft
    groundspeed    ground speed in kt (equal to the true airspeed, no wind)
    vertical_rate  vertical speed in ft/min
"""
import openap
import pandas as pd


def simulate_flight(airplane: str, oew: float, flight_data: pd.DataFrame,
                    payload: float = 0, reserve: float = 0):
    """
    Simulate a flight backwards, from landing to take-off.

    The simulation starts with the landing mass (OEW + payload + reserve fuel)
    and walks through the flight profile from the last row to the first. In
    each step OpenAP calculates the fuel flow for the current mass, and the fuel
    burned in this step is added back to the mass. The mass after the first row
    is the take-off mass, and the trip fuel is the difference between take-off
    and landing mass. A warning is printed if the take-off mass is above the
    MTOW of the aircraft.

    Args:
        airplane (str) : OpenAP aircraft type code, e.g. "b789"
        oew (float) : operating empty weight in kg, must be positive
        flight_data (DataFrame) : flight profile ordered by time with the columns
            t, altitude, groundspeed and vertical_rate (see module description)
        payload (float) : payload in kg
        reserve (float) : reserve fuel in kg that is still on board at landing

    Returns:
        dict: Simulation result with the keys

            * "fuel_consumed" (float): trip fuel in kg
            * "co2_emissions" (float): emitted CO2 in kg
            * "takeoff_mass" (float): mass at the start of the flight in kg
            * "landing_mass" (float): mass at the end of the flight in kg
            * "flight_data" (DataFrame): copy of flight_data with the additional
              columns d_ts (s), fuel_flow (kg/s), fuel (kg) and co2 (kg)

    Raises:
        ValueError: If oew is not positive.
    """
    if oew <= 0:
        raise ValueError(f"oew must be positive, got {oew}")

    # OpenAP models for the fuel flow and for the emissions of this aircraft.
    fuelflow = openap.FuelFlow(airplane)
    emission = openap.Emission(ac=airplane)

    result = flight_data.copy()
    # Time step of each row in seconds (until the next row, 0 for the last row).
    result["d_ts"] = result["t"].diff().shift(-1).fillna(0)

    # Start at the end of the flight: the aircraft lands with empty weight, payload and reserve.
    landing_mass = oew + payload + reserve
    mass = landing_mass
    landed = True               # True until the first airborne row is reached (counting backwards)
    fuel_flows = []

    # Walk through the flight backwards. The fuel flow of each row is calculated
    # with the current mass, then the fuel of this row is added back to the mass.
    for _, row in result[::-1].iterrows():                      # last row first
        if row.altitude > 0:                                    # airborne: descent, cruise, climb
            landed = False
            ff = float(fuelflow.enroute(mass=mass, tas=row.groundspeed,
                                        alt=row.altitude, vs=row.vertical_rate))
        elif landed:                                            # landing roll: no fuel burn
            ff = 0.0
        else:                                                   # take-off roll
            ff = float(fuelflow.takeoff(tas=row.groundspeed, alt=0))

        fuel_flows.append(ff)
        mass += ff * row.d_ts                                   # add the fuel back

    # Fuel flow in kg/s, fuel in kg per row and CO2 in kg per row.
    result["fuel_flow"] = fuel_flows[::-1]                      # back to normal (forward) order
    result["fuel"] = result["fuel_flow"] * result["d_ts"]
    result["co2"] = emission.co2(result["fuel_flow"]) * result["d_ts"] / 1000   # g -> kg

    # After the backwards walk, mass is the take-off mass. Warn if it is too high.
    mtow = openap.prop.aircraft(airplane)["mtow"]
    if mass > mtow:
        print(f"Warning: takeoff mass {mass:,.0f} kg is above MTOW {mtow:,} kg")

    return {
        "fuel_consumed": result["fuel"].sum(),
        "co2_emissions": result["co2"].sum(),
        "takeoff_mass": mass,
        "landing_mass": landing_mass,
        "flight_data": result,
    }

def phase_times(flight):
    """
    Calculate the time spent in each flight phase.

    The cruise is the stretch from the first to the last row that is close to
    the maximum altitude (above 95 %) and has a vertical rate of zero. Rows
    before the cruise are take-off (on the ground) and climb (airborne), rows
    after it are descent (airborne) and landing (on the ground). The row order
    is taken from the DataFrame index, so a default index (0, 1, 2, ...) is
    expected.

    Args:
        flight (DataFrame) : flight profile with the columns t (s), altitude (ft)
            and vertical_rate (ft/min)

    Returns:
        dict[str, float]: Minutes per phase with the keys "takeoff", "climb",
            "cruise", "descent" and "landing", e.g. {"takeoff": 1.3, "climb": 23.2, ...}.

    Raises:
        IndexError: If the flight has no level cruise segment near its maximum altitude.
    """
    step = flight["t"].diff().shift(-1).fillna(0)            # seconds until the next row
    in_air = flight["altitude"] > 0
    top = flight["altitude"] > 0.95 * flight["altitude"].max() # rows close to the maximum altitude
    cruise = flight[top & (flight["vertical_rate"] == 0)]    # level flight at the top
    start, end = cruise.index[0], cruise.index[-1]           # first and last cruise row
    row = flight.index

    # One True/False mask per phase, telling which rows belong to the phase.
    phases = {
        "takeoff": ~in_air & (row < start),         # on the ground before the cruise
        "climb": in_air & (row < start),            # airborne before the cruise
        "cruise": (row >= start) & (row <= end),
        "descent": in_air & (row > end),            # airborne after the cruise
        "landing": ~in_air & (row > end),           # on the ground after the cruise
    }

    # Add up the time steps of the rows of each phase and convert to minutes.
    result_in_minutes ={}                       # phase name -> minutes
    for phase, is_phase in phases.items():      # phase = name, is_phase = True/False mask
        seconds = step[is_phase].sum()          # add up the seconds of this phase
        result_in_minutes[phase] = float(seconds / 60)    # seconds to minutes
    return result_in_minutes
