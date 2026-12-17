import openap
import pandas as pd


def simulate_flight(airplane: str, oew: float, flight_data: pd.DataFrame,
                    payload: float = 0, reserve: float = 0):
    """Simulate a flight backwards, from landing to takeoff. Masses in kg."""
    if oew <= 0:
        raise ValueError(f"oew must be positive, got {oew}")

    fuelflow = openap.FuelFlow(airplane)
    emission = openap.Emission(ac=airplane)

    result = flight_data.copy()
    result["d_ts"] = result["t"].diff().shift(-1).fillna(0)     # seconds per row

    landing_mass = oew + payload + reserve
    mass = landing_mass
    landed = True
    fuel_flows = []

    for _, row in result[::-1].iterrows():                      # last row first
        if row.altitude > 0:                                    # descent, cruise, climb
            landed = False
            ff = float(fuelflow.enroute(mass=mass, tas=row.groundspeed,
                                        alt=row.altitude, vs=row.vertical_rate))
        elif landed:                                            # landing roll
            ff = 0.0
        else:                                                   # takeoff roll
            ff = float(fuelflow.takeoff(tas=row.groundspeed, alt=0))

        fuel_flows.append(ff)
        mass += ff * row.d_ts                                   # add the fuel back

    result["fuel_flow"] = fuel_flows[::-1]                      # back to normal order
    result["fuel"] = result["fuel_flow"] * result["d_ts"]
    result["co2"] = emission.co2(result["fuel_flow"]) * result["d_ts"] / 1000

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
    """Time spent in each flight phase, in minutes.
    args : 
        flight dataframe
    returns : 
        dict {"takeoff" : 10 minutes, ....} 
    """
    step = flight["t"].diff().shift(-1).fillna(0)            # seconds per row
    in_air = flight["altitude"] > 0
    top = flight["altitude"] > 0.95 * flight["altitude"].max() # is the aircraft near its highes altitudes?
    cruise = flight[top & (flight["vertical_rate"] == 0)]
    start, end = cruise.index[0], cruise.index[-1]           # first and last cruise row
    row = flight.index

    phases = {
        "takeoff": ~in_air & (row < start),
        "climb": in_air & (row < start),
        "cruise": (row >= start) & (row <= end),
        "descent": in_air & (row > end),
        "landing": ~in_air & (row > end),
    }

    result_in_minutes ={}                       #create a new temp and empty dictionary
    for phase, is_phase in phases.items():      #phase= key , is_phase = value true or false
        seconds = step[is_phase].sum()          # add up the seconds of this phase
        result_in_minutes[phase] = float(seconds / 60)    # seconds to minutes
    return result_in_minutes
