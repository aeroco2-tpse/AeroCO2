"""collective fixture for all tests."""
from pathlib import Path

import pandas as pd
import pytest

REFERENCE_FLIGHT = (
    Path(__file__).resolve().parent.parent
    / "data" / "reference_flights" / "flight_a319_opensky.csv"
)


@pytest.fixture
def reference_flight_path() -> Path:
    return REFERENCE_FLIGHT


@pytest.fixture
def reference_flight() -> pd.DataFrame:
    """Tests the chosen reference flight (Paris -> Stockholm)"""
    from aeroco2.flight_data import load_flight_data

    return load_flight_data(REFERENCE_FLIGHT)


@pytest.fixture
def cruise_flight() -> pd.DataFrame:
    """Tests a 5 min steady flight"""
    n = 5
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01 12:00", periods=n, freq="60s", tz="UTC"),
            "altitude": [35000.0] * n,       # ft
            "groundspeed": [450.0] * n,      # kt
            "vertical_rate": [0.0] * n,      # ft/min
            "d_ts": [60.0] * n,              # s
        }
    )