import pandas as pd
from pathlib import Path

# --- Allowed bounds (single source of truth) ---
COMPONENTS = [
    "ife_seat_display", "oven", "galley_chiller",
    "water_boiler", "cabin_lighting", "in_seat_power",
]

BOUNDS = {
    "power":              (0.0, None),   # W, >= 0, no upper limit
    "count":              (0.0, 10_000), # pcs, >= 0
    "duty_cycle_percent": (0.0, 100.0),  # % in the source file
    "reduction_factor":   (0.0, 1.0),    # fraction 0..1
}


def _check_bounds(df: pd.DataFrame, col: str, lo: float, hi: float | None,
                  label: str | None = None) -> None:
    """Raise ValueError if the column contains values outside [lo, hi]."""
    if col not in df.columns:
        return
    series = pd.to_numeric(df[col], errors="coerce")
    bad_low = series < lo
    bad_high = (series > hi) if hi is not None else pd.Series(False, index=series.index)

    if bad_low.any() or bad_high.any():
        rows = df[bad_low | bad_high][["component", col]].to_dict("records") \
            if "component" in df.columns else \
            df[bad_low | bad_high][[col]].to_dict("records")
        name = label or col
        raise ValueError(
            f"Column '{col}' out of range [{lo}, {hi}]. Bad rows: {rows}"
        )


def validate_components(df: pd.DataFrame) -> None:
    """Validate bounds and types. Raises ValueError with a clear message."""
    required = {"component", "power", "count", "duty_cycle", "reduction_factor"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if df["component"].isna().any():
        raise ValueError("Column 'component' contains empty values")

    unknown = set(df["component"]) - set(COMPONENTS)
    if unknown:
        raise ValueError(f"Unknown components: {sorted(unknown)}")

    _check_bounds(df, "power", *BOUNDS["power"])
    _check_bounds(df, "count", *BOUNDS["count"])
    _check_bounds(df, "duty_cycle", *BOUNDS["duty_cycle_percent"], label="duty_cycle (%)")
    _check_bounds(df, "reduction_factor", *BOUNDS["reduction_factor"])


def load_cabin_components(path: str | Path) -> pd.DataFrame:
    # try to read the file and check whether it is separated by \t or ,
    try:
        df = pd.read_csv(path, sep="\t")
        if len(df.columns) < 5:
            df = pd.read_csv(path, sep=",")
    except Exception:
        df = pd.read_csv(path, sep=",")

    df.columns = df.columns.str.strip()

    df = df[df["component"].isin(COMPONENTS)].copy()

    # rename
    df = df.rename(columns={"count_per_basis": "count"})

    # Convert to numeric before validation
    for col in ("power", "count", "duty_cycle", "reduction_factor"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # VALIDATE BEFORE TRANSFORMATIONS (duty_cycle is still in percent)
    validate_components(df)

    # Transformations after validation
    df["duty_cycle"] = df["duty_cycle"] / 100.0
    # reduction_factor is already a fraction 0..1; if it is in percent in the file, uncomment:
    # df["reduction_factor"] = df["reduction_factor"] / 100.0

    columns_needed = ["component", "power", "count", "duty_cycle", "reduction_factor"]
    return df[columns_needed].reset_index(drop=True)
