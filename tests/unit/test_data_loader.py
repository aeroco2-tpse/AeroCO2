import pandas as pd
import pytest

from aeroco2.data_loader import load_flight_data,prepare_components_for_config,load_components,load_config
# ============================================================
#Fixtures
# ============================================================
@pytest.fixture
def components():
    return pd.DataFrame({
        "component": ["economy_seat", "business_seat", "carpet", "oven"],
        "count_basis": ["economy_seats", "business_seats", "fixed", "total_seats"],
        "count_per_basis": [1, 1, 230, 0.03125],
        "unit_mass": [12, 85, 1.85, 17.23]
    })


@pytest.fixture
def config():
    return pd.Series({
        "economy_seats": 262,
        "business_seats": 28,
        "total_seats": 290
    })

# ============================================================
# test load_flight_data 
# ============================================================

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

# ============================================================
# test prepare_components_for_config
# ============================================================

def test_quantity_is_calculated_correctly(components, config):
    result = prepare_components_for_config(components, config)

    assert result["quantity"].tolist() == pytest.approx([
        262, 28, 230, 9.0625
    ])

def test_total_weight_is_calculated_correctly(components, config):
    result = prepare_components_for_config(components, config)

    assert result["total_weight"].tolist() == pytest.approx([
    3144, 2380, 425.5, 156.146875
    ])

def test_unknown_count_basis_raises_error(components, config):
    components.loc[0, "count_basis"] = "unknown_basis"

    with pytest.raises(ValueError, match="Unknown count_basis"):
        prepare_components_for_config(components, config)

# ============================================================
# test load_components
# ============================================================

def test_load_components(tmp_path):
    path = tmp_path / "components.csv"
    path.write_text(
        "component,unit_mass\n"
        "economy_seat,12\n"
        "business_seat,85\n"
    )

    df = load_components(path)

    assert len(df) == 2
    assert "component" in df.columns
    assert df.loc[0, "unit_mass"] == 12

# ============================================================
# test load_config()
# ============================================================

def test_load_config(tmp_path):
    path = tmp_path / "config.csv"
    path.write_text(
        "config_id,economy_seats,business_seats,total_seats\n"
        "dual_class,262,28,290\n"
    )

    df = load_config(path)

    assert len(df) == 1
    assert df.loc[0, "config_id"] == "dual_class"
    assert df.loc[0, "total_seats"] == 290