import pandas as pd
from aeroco2.config import CabinConfig

def load_flight_data(filepath):
    """
    Load flight data from a CSV file.

    Args:
        filepath (path) : path to the csv file

    Returns:
        DataFrame: Loaded flight data.
    """
    df = pd.read_csv(filepath, parse_dates=["timestamp"], dtype={"icao24": str},)
    df = df.assign(d_ts=lambda d: d.timestamp.diff().dt.total_seconds().bfill().fillna(0.0))
    return df

def load_components(filepath):
    """
    Load component data from a CSV file.

    Args:
        filepath (path) : path to the csv file
    
    Returns:
        DataFrame: Loaded component data.
    """
    df = pd.read_csv(filepath)
    return df

def load_config(filepath):
    """
    Load config data from a CSV file.

    Args:
        filepath (path) : path to the csv file
    
    Returns:
        return {config_id: CabinConfig}.
    """
    df = pd.read_csv(filepath)
    configs = {}
    for _, row in df.iterrows():
        values = {name: row[name] for name in CabinConfig.COUNT_FIELDS}
        configs[row["config_id"]] = CabinConfig(row["aircraft"], **values)
    return configs

