import pandas as pd
import pytest

from aeroco2.flight_data import load_flight_data

CSV_HEADER = "timestamp,icao24,altitude,groundspeed,vertical_rate\n"


def write_csv(tmp_path, rows: list[str]):
    path = tmp_path / "flight.csv"
    path.write_text(CSV_HEADER + "\n".join(rows) + "\n")
    return path


# ---------- small, temporary CSV-file (tmp_path) ----------

def test_timestamp_is_parsed_as_datetime(tmp_path):
    path = write_csv(tmp_path, [
        "2024-01-01 12:00:00+00:00,00a1b2,10000,300,0",
        "2024-01-01 12:01:00+00:00,00a1b2,10100,300,0",
    ])
    df = load_flight_data(path)
    assert pd.api.types.is_datetime64_any_dtype(df["timestamp"])


def test_d_ts_is_time_difference_in_seconds(tmp_path):
    path = write_csv(tmp_path, [
        "2024-01-01 12:00:00+00:00,00a1b2,10000,300,0",
        "2024-01-01 12:01:00+00:00,00a1b2,10100,300,0",
        "2024-01-01 12:03:00+00:00,00a1b2,10200,300,0",   
    ])
    df = load_flight_data(path)
    assert df["d_ts"].tolist() == [60.0, 60.0, 120.0]


def test_icao24_keeps_leading_zeros(tmp_path):
    path = write_csv(tmp_path, [
        "2024-01-01 12:00:00+00:00,000123,10000,300,0",
        "2024-01-01 12:01:00+00:00,000123,10100,300,0",
    ])
    df = load_flight_data(path)
    assert df["icao24"].tolist() == ["000123", "000123"]


def test_original_columns_are_kept(tmp_path):
    path = write_csv(tmp_path, ["2024-01-01 12:00:00+00:00,00a1b2,10000,300,0",
                                "2024-01-01 12:01:00+00:00,00a1b2,10100,300,0"])
    df = load_flight_data(path)
    assert {"altitude", "groundspeed", "vertical_rate"} <= set(df.columns)


# ---------- failure cases ----------

def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_flight_data("not_real.csv")


def test_missing_timestamp_column_raises(tmp_path):
    path = tmp_path / "broken.csv"
    path.write_text("icao24,altitude\n000123,100\n")
    with pytest.raises(ValueError):
        load_flight_data(path)


def test_single_row_has_valid_d_ts(tmp_path):
    path = write_csv(tmp_path, ["2024-01-01 12:00:00+00:00,00a1b2,10000,300,0"])
    df = load_flight_data(path)
    assert df["d_ts"].notna().all()


# ---------- real reference file ----------

def test_reference_flight_has_required_columns(reference_flight):
    required = {"timestamp", "altitude", "groundspeed", "vertical_rate", "d_ts"}
    assert required <= set(reference_flight.columns)


def test_reference_flight_is_not_empty(reference_flight):
    assert len(reference_flight) > 0


def test_reference_flight_timestamps_are_strictly_increasing(reference_flight):
    assert reference_flight["timestamp"].is_monotonic_increasing
    assert (reference_flight["d_ts"] > 0).all()


def test_reference_flight_has_no_missing_values_in_model_inputs(reference_flight):
    inputs = reference_flight[["altitude", "groundspeed", "vertical_rate", "d_ts"]]
    assert not inputs.isna().any().any()

