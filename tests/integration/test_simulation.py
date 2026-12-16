import pandas as pd
import pytest

from aeroco2.flight_model import simulate_flight

CO2_PER_KG_FUEL = 3.16   # ICAO-factor

# simulate_flight starts from the landing mass (oew + payload + reserve).
# 66000 kg takeoff mass - 4971 kg fuel, so the reference flight takes off with about 66 t.
REFERENCE_LANDING_MASS = 61029


# ---------- structure of the results ----------

def test_result_contains_expected_keys(cruise_flight):
    result = simulate_flight("A319", 66000, cruise_flight)
    assert set(result) == {"fuel_consumed", "co2_emissions", "flight_data",
                           "takeoff_mass", "landing_mass"}


def test_result_flight_data_has_new_columns_and_same_length(cruise_flight):
    result = simulate_flight("A319", 66000, cruise_flight)
    df = result["flight_data"]
    assert {"fuel_flow", "fuel", "co2"} <= set(df.columns)
    assert len(df) == len(cruise_flight)


def test_input_dataframe_is_not_modified(cruise_flight):
    before = cruise_flight.copy()
    simulate_flight("A319", 66000, cruise_flight)
    pd.testing.assert_frame_equal(cruise_flight, before)


# ---------- pyhsical properties ----------

def test_fuel_and_co2_are_positive(cruise_flight):
    result = simulate_flight("A319", 66000, cruise_flight)
    assert result["fuel_consumed"] > 0
    assert result["co2_emissions"] > 0


def test_mass_balance(cruise_flight):
    result = simulate_flight("A319", 66000, cruise_flight)
    assert result["takeoff_mass"] - result["fuel_consumed"] == pytest.approx(result["landing_mass"])


def test_co2_is_3_16_times_fuel(cruise_flight):
    result = simulate_flight("A319", 66000, cruise_flight)
    assert result["co2_emissions"] == pytest.approx(CO2_PER_KG_FUEL * result["fuel_consumed"], rel=1e-3)


def test_longer_flight_burns_more_fuel(cruise_flight):
    short = simulate_flight("A319", 66000, cruise_flight.iloc[:2])
    long = simulate_flight("A319", 66000, cruise_flight)
    assert long["fuel_consumed"] > short["fuel_consumed"]


def test_lighter_aircraft_burns_less_fuel(cruise_flight):
    heavy = simulate_flight("A319", 66000, cruise_flight)
    light = simulate_flight("A319", 65000, cruise_flight)
    assert light["fuel_consumed"] < heavy["fuel_consumed"]
    assert light["co2_emissions"] < heavy["co2_emissions"]


@pytest.mark.parametrize("lighter_mass", [65000, 60000, 55000])
def test_fuel_decreases_monotonically_with_mass(cruise_flight, lighter_mass):
    base = simulate_flight("A319", 66000, cruise_flight)["fuel_consumed"]
    lighter = simulate_flight("A319", lighter_mass, cruise_flight)["fuel_consumed"]
    assert lighter < base


# ---------- edge cases & failure cases ----------

def test_empty_flight_burns_nothing():
    empty = pd.DataFrame({"t": [], "altitude": [], "groundspeed": [], "vertical_rate": []})
    result = simulate_flight("A319", 66000, empty)
    assert result["fuel_consumed"] == 0
    assert result["takeoff_mass"] == 66000


def test_unknown_aircraft_raises(cruise_flight):
    with pytest.raises(ValueError):
        simulate_flight("XYZ999", 66000, cruise_flight)


@pytest.mark.parametrize("bad_mass", [0, -5000])
def test_non_positive_mass_is_rejected(cruise_flight, bad_mass):
    with pytest.raises(ValueError):
        simulate_flight("A319", bad_mass, cruise_flight)


# ---------- Integration tests with the example flight ----------

def test_reference_flight_values_are_plausible(reference_flight_with_t):
    """regression test
    reference values from a run with openap 2.6.2:
    ~4971 kg fuel, ~15708 kg CO2. Tolerance 5%, to account for model updates."""
    result = simulate_flight("A319", REFERENCE_LANDING_MASS, reference_flight_with_t)
    assert result["fuel_consumed"] == pytest.approx(4971, rel=0.05)
    assert result["co2_emissions"] == pytest.approx(15708, rel=0.05)


def test_reference_flight_saving_from_1000kg_less_mass_is_plausible(reference_flight_with_t):
    """1 t less mass saves a plausible amount. Expected is about 0,9% but it leaves some toleranz."""
    base = simulate_flight("A319", REFERENCE_LANDING_MASS, reference_flight_with_t)["fuel_consumed"]
    light = simulate_flight("A319", REFERENCE_LANDING_MASS - 1000, reference_flight_with_t)["fuel_consumed"]
    saving_percent = (base - light) / base * 100
    assert 0.3 < saving_percent < 3