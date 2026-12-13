import pandas as pd
import pytest

from aeroco2.config import CabinConfig
from aeroco2.data_loader import load_flight_data, load_components, load_config


# ---------- small CSV files written into a temporary folder ----------

@pytest.fixture
def flight_csv(tmp_path):
    path = tmp_path / "flight.csv"
    path.write_text(
        "timestamp,icao24,altitude,groundspeed\n"
        "2024-05-01 10:00:00,0a1b2c,0,0\n"
        "2024-05-01 10:00:10,0a1b2c,500,150\n"
        "2024-05-01 10:00:30,0a1b2c,1500,200\n"
    )
    return path


@pytest.fixture
def components_csv(tmp_path):
    path = tmp_path / "components.csv"
    path.write_text(
        "component,count_basis,count_per_basis,unit_mass,unit_mass_source\n"
        "economy_seat,economy_seats,1,12.0,[6]\n"
        "oven,total_seats,0.03125,17.23,[15]\n"
    )
    return path


@pytest.fixture
def config_csv(tmp_path):
    path = tmp_path / "configs.csv"
    path.write_text(
        "config_id,aircraft,airline,first_seats,business_seats,premium_economy_seats,"
        "economy_seats,carpet_area_m2,cabin_lights,meal_trolleys,galley_chillers,water_boilers\n"
        "air_france,b789,Air France,0,30,21,228,230,200,30,5,6\n"
        "lufthansa_allegris,b789,Lufthansa,0,28,28,231,230,200,30,5,6\n"
    )
    return path


# ---------- load_flight_data ----------

def test_flight_data_rows(flight_csv):
    df = load_flight_data(flight_csv)
    assert len(df) == 3


def test_flight_data_timestamp_is_datetime(flight_csv):
    df = load_flight_data(flight_csv)
    assert pd.api.types.is_datetime64_any_dtype(df["timestamp"])


def test_flight_data_icao24_is_text(flight_csv):
    df = load_flight_data(flight_csv)
    assert df["icao24"].iloc[0] == "0a1b2c"


def test_flight_data_icao24_keeps_leading_zeros(tmp_path):
    path = tmp_path / "flight.csv"
    path.write_text("timestamp,icao24\n2024-05-01 10:00:00,012345\n")
    df = load_flight_data(path)
    assert df["icao24"].iloc[0] == "012345"       # not the number 12345


def test_flight_data_time_steps(flight_csv):
    df = load_flight_data(flight_csv)
    # 10 s, then 20 s between rows; first row copies the next value (bfill)
    assert list(df["d_ts"]) == [10.0, 10.0, 20.0]


def test_flight_data_single_row(tmp_path):
    path = tmp_path / "flight.csv"
    path.write_text("timestamp,icao24\n2024-05-01 10:00:00,0a1b2c\n")
    df = load_flight_data(path)
    assert list(df["d_ts"]) == [0.0]               # nothing to diff → fillna(0.0)


# ---------- load_components ----------

def test_components_returns_dataframe(components_csv):
    df = load_components(components_csv)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2


def test_components_values(components_csv):
    df = load_components(components_csv)
    seat = df.loc[df["component"] == "economy_seat"].iloc[0]
    assert seat["count_basis"] == "economy_seats"
    assert seat["unit_mass"] == 12.0


def test_components_keeps_extra_columns(components_csv):
    df = load_components(components_csv)
    assert "unit_mass_source" in df.columns


# ---------- load_config ----------

def test_config_returns_dict_of_cabinconfig(config_csv):
    configs = load_config(config_csv)
    assert isinstance(configs, dict)
    assert all(isinstance(c, CabinConfig) for c in configs.values())


def test_config_keys_are_config_ids(config_csv):
    configs = load_config(config_csv)
    assert list(configs) == ["air_france", "lufthansa_allegris"]


def test_config_values(config_csv):
    cfg = load_config(config_csv)["air_france"]
    assert cfg.aircraft == "b789"
    assert cfg.business_seats == 30
    assert cfg.premium_economy_seats == 21
    assert cfg.economy_seats == 228
    assert cfg.carpet_area_m2 == 230
    assert cfg.total_seats == 279


def test_config_missing_column(tmp_path):
    path = tmp_path / "configs.csv"
    path.write_text(
        "config_id,aircraft,first_seats\n"        # most count columns missing
        "x,b789,0\n"
    )
    with pytest.raises(KeyError):
        load_config(path)


def test_config_negative_value(tmp_path):
    path = tmp_path / "configs.csv"
    path.write_text(
        "config_id,aircraft,first_seats,business_seats,premium_economy_seats,"
        "economy_seats,carpet_area_m2,cabin_lights,meal_trolleys,galley_chillers,water_boilers\n"
        "bad,b789,0,30,21,-5,230,200,30,5,6\n"
    )
    with pytest.raises(ValueError, match="economy_seats"):
        load_config(path)