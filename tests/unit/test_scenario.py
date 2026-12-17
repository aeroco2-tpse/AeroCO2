import pandas as pd
import pytest

from unittest.mock import patch, call

from aeroco2.cabin import CabinConfig
from aeroco2.calculations import fuel_from_phases
from aeroco2.scenario import CO2_FACTOR, compare_scenarios, savings_per_component

OEW = 40000
PAYLOAD = 10000
RESERVE = 2000


@pytest.fixture
def config():
    """Small artificial cabin: 100 economy seats and 50 m2 carpet."""
    return CabinConfig(
        aircraft="a319",
        first_seats=0, business_seats=0, premium_economy_seats=0, economy_seats=100,
        carpet_area_m2=50, cabin_lights=0, meal_trolleys=0,
        galley_chillers=0, water_boilers=0,
    )


@pytest.fixture
def components():
    """Two components without power: seats 1000 kg, carpet 100 kg in total."""
    return pd.DataFrame({
        "component": ["economy_seat", "carpet"],
        "count_basis": ["economy_seats", "carpet_area_m2"],
        "count_per_basis": [1, 1],
        "unit_mass": [10.0, 2.0],
        "power": [0.0, 0.0],
        "duty_cycle": [0.0, 0.0],
    })


@pytest.fixture
def mass_changes():
    """Changes in percent with a total saving of 15 kg (10 kg seats + 5 kg carpet)."""
    return {"economy_seat": -1, "carpet": -5}


# ---------- Weight calculation ----------

def test_weight_saving_is_calculated(config, components, cruise_flight, mass_changes):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        result = compare_scenarios(
            config, components, cruise_flight, OEW, PAYLOAD, RESERVE, mass_changes
        )

    assert result["oew_saved"] == pytest.approx(15)


def test_new_oew_is_calculated(config, components, cruise_flight, mass_changes):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        result = compare_scenarios(
            config, components, cruise_flight, OEW, PAYLOAD, RESERVE, mass_changes
        )

    assert result["adjusted"]["oew"] == pytest.approx(39985)
    assert result["baseline"]["oew"] == pytest.approx(40000)


# ---------- Flight simulation ----------

def test_simulate_flight_is_called_twice(config, components, cruise_flight, mass_changes):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        compare_scenarios(
            config, components, cruise_flight, OEW, PAYLOAD, RESERVE, mass_changes
        )

    assert mock_simulate.call_count == 2

    assert mock_simulate.call_args_list == [
        call("a319", 40000, cruise_flight, PAYLOAD, RESERVE),
        call("a319", pytest.approx(39985), cruise_flight, PAYLOAD, RESERVE),
    ]


# ---------- Savings calculation ----------

def test_fuel_and_co2_savings_are_calculated(
    config, components, cruise_flight, mass_changes
):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        result = compare_scenarios(
            config, components, cruise_flight, OEW, PAYLOAD, RESERVE, mass_changes
        )

    assert result["fuel_saved"] == pytest.approx(50)
    assert result["co2_saved"] == pytest.approx(158)


# ---------- Edge cases ----------

def test_no_weight_saving(config, components, cruise_flight):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 5000, "co2_emissions": 15800},
        ]

        result = compare_scenarios(
            config, components, cruise_flight, OEW, PAYLOAD, RESERVE, {"economy_seat": 0}
        )

    assert result["oew_saved"] == 0
    assert result["adjusted"]["oew"] == 40000
    assert result["fuel_saved"] == 0
    assert result["co2_saved"] == 0


def test_savings_exceeding_oew_are_rejected(config, components, cruise_flight):
    # the seats weigh 1000 kg, more than the OEW of 500 kg
    with pytest.raises(ValueError, match="oew must be positive"):
        compare_scenarios(
            config, components, cruise_flight, 500, PAYLOAD, RESERVE, {"economy_seat": -100}
        )


# ---------- Savings per component ----------

@pytest.fixture
def powered_components(components):
    """Same components, but the carpet uses 100 W per m2 all the time (5 kW in total)."""
    return components.assign(power=[0.0, 100.0], duty_cycle=[0.0, 100.0])


@pytest.fixture
def mock_simulate():
    """Replace simulate_flight: the fuel is always 10 % of the OEW."""
    def fake_flight(airplane, oew, flight_data, payload, reserve):
        return {"fuel_consumed": 0.1 * oew}

    with patch("aeroco2.scenario.simulate_flight", side_effect=fake_flight) as mock:
        yield mock


def test_baseline_is_simulated_once(
    config, components, cruise_flight, mass_changes, mock_simulate
):
    savings_per_component(
        config, components, cruise_flight, OEW, PAYLOAD, RESERVE, mass_changes
    )

    # baseline, only the seats changed, only the carpet changed
    simulated_oews = [c.args[1] for c in mock_simulate.call_args_list]
    assert simulated_oews == pytest.approx([40000, 39990, 39995])


def test_unchanged_component_is_not_in_result(
    config, components, cruise_flight, mock_simulate
):
    result = savings_per_component(
        config, components, cruise_flight, OEW, PAYLOAD, RESERVE,
        mass_changes={"economy_seat": -10, "carpet": 0}, power_changes={"carpet": 0},
    )

    assert list(result["component"]) == ["economy_seat"]


def test_mass_only_component(config, powered_components, cruise_flight, mock_simulate):
    result = savings_per_component(
        config, powered_components, cruise_flight, OEW, PAYLOAD, RESERVE,
        mass_changes={"economy_seat": -10},
    )

    row = result.iloc[0]
    assert row["mass_saved_kg"] == pytest.approx(100)
    assert row["mass_fuel_saved_kg"] == pytest.approx(10)
    assert row["power_fuel_saved_kg"] == 0
    assert row["co2_saved_kg"] == pytest.approx(31.6)


def test_power_only_component(config, powered_components, cruise_flight, mock_simulate):
    result = savings_per_component(
        config, powered_components, cruise_flight, OEW, PAYLOAD, RESERVE,
        power_changes={"carpet": -50},
    )

    # 5 kW reduced by 50 % for the 4 minutes of cruise_flight
    expected_fuel = fuel_from_phases(2.5, {"cruise": 4})
    row = result.iloc[0]
    assert row["component"] == "carpet"
    assert row["mass_saved_kg"] == 0
    assert row["mass_fuel_saved_kg"] == 0
    assert row["power_fuel_saved_kg"] == pytest.approx(expected_fuel)
    assert row["co2_saved_kg"] == pytest.approx(expected_fuel * CO2_FACTOR)
    assert mock_simulate.call_count == 1       # only the baseline


def test_result_is_sorted_by_co2(config, components, cruise_flight, mock_simulate):
    # the seats come first in the table, but save less (10 kg) than the carpet (50 kg)
    result = savings_per_component(
        config, components, cruise_flight, OEW, PAYLOAD, RESERVE,
        mass_changes={"economy_seat": -1, "carpet": -50},
    )

    assert list(result["component"]) == ["carpet", "economy_seat"]
    assert result["co2_saved_kg"].is_monotonic_decreasing


def test_savings_unknown_component_is_rejected(
    config, components, cruise_flight, mock_simulate
):
    with pytest.raises(ValueError, match="Unknown component"):
        savings_per_component(
            config, components, cruise_flight, OEW, PAYLOAD, RESERVE, {"spaceship": -10}
        )

    mock_simulate.assert_not_called()
