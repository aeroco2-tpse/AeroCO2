import pandas as pd
import pytest

from unittest.mock import patch, call

from aeroco2.cabin import CabinConfig
from aeroco2.scenario import compare_scenarios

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
