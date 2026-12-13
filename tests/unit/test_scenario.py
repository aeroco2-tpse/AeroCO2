
import pandas as pd
import pytest

from unittest.mock import patch, call

from aeroco2.scenario import compare_flight_scenarios


@pytest.fixture
def flight_data():
    """Small artificial flight dataset."""
    return pd.DataFrame({
        "altitude": [35000, 35000],
        "groundspeed": [450, 450],
        "vertical_rate": [0, 0],
        "d_ts": [60, 60],
    })


@pytest.fixture
def selected_components():
    """Two selected components with a total saving of 15 kg."""
    return pd.DataFrame({
        "quantity": [10, 5],
        "unit_mass": [10, 20],
        "reduction_percent": [10, 5],
    })


# ---------- Weight calculation ----------

def test_weight_saving_is_calculated(flight_data, selected_components):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        result = compare_flight_scenarios(
            "A319", 66000, flight_data, selected_components
        )

    assert result["weight_saving"] == pytest.approx(15)


def test_new_mass_is_calculated(flight_data, selected_components):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        result = compare_flight_scenarios(
            "A319", 66000, flight_data, selected_components
        )

    assert result["new_mass"] == pytest.approx(65985)
    assert result["baseline_mass"] == pytest.approx(66000)


# ---------- Flight simulation ----------

def test_simulate_flight_is_called_twice(flight_data, selected_components):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        compare_flight_scenarios(
            "A319", 66000, flight_data, selected_components
        )

    assert mock_simulate.call_count == 2

    assert mock_simulate.call_args_list == [
        call(
            airplane="A319",
            mass_takeoff_assumed=66000,
            flight_data=flight_data,
        ),
        call(
            airplane="A319",
            mass_takeoff_assumed=65985,
            flight_data=flight_data,
        ),
    ]


# ---------- Savings calculation ----------

def test_fuel_and_co2_savings_are_calculated(
    flight_data, selected_components
):
    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 4950, "co2_emissions": 15642},
        ]

        result = compare_flight_scenarios(
            "A319", 66000, flight_data, selected_components
        )

    assert result["fuel_saved"] == pytest.approx(50)
    assert result["co2_saved"] == pytest.approx(158)


# ---------- Edge cases ----------

def test_no_weight_saving(flight_data):
    components = pd.DataFrame({
        "quantity": [10],
        "unit_mass": [15],
        "reduction_percent": [0],
    })

    with patch("aeroco2.scenario.simulate_flight") as mock_simulate:
        mock_simulate.side_effect = [
            {"fuel_consumed": 5000, "co2_emissions": 15800},
            {"fuel_consumed": 5000, "co2_emissions": 15800},
        ]

        result = compare_flight_scenarios(
            "A319", 66000, flight_data, components
        )

    assert result["weight_saving"] == 0
    assert result["new_mass"] == 66000
    assert result["fuel_saved"] == 0
    assert result["co2_saved"] == 0


def test_savings_exceeding_baseline_mass_are_rejected(flight_data):
    components = pd.DataFrame({
        "quantity": [10],
        "unit_mass": [10000],
        "reduction_percent": [100],
    })

    with pytest.raises(ValueError):
        compare_flight_scenarios(
            "A319", 66000, flight_data, components
        )
