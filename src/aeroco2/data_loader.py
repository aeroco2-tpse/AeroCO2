import pandas as pd
from aeroco2.cabin import CabinConfig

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

def prepare_components_for_config(components: pd.DataFrame, config: pd.Series) -> pd.DataFrame:
    """
    Prepare the components DataFrame for the config DataFrame.

    Args:
        components (DataFrame): The components DataFrame.
        config (DataFrame): The config DataFrame.
    Returns:
        DataFrame: Prepared components DataFrame.
    """
    simulation_components = components.copy()
    for index,row in simulation_components.iterrows():
        if row["count_basis"] == "fixed":
            simulation_components.loc[index, "quantity"] =row["count_per_basis"]
        else:
            if row["count_basis"] not in config.index:
                raise ValueError(
                f"Unknown count_basis: {row['count_basis']}"
                )
            simulation_components.loc[index, "quantity"] =row["count_per_basis"]*config[row["count_basis"]]
        

    simulation_components["total_weight"]=simulation_components["quantity"]*simulation_components["unit_mass"]
    return simulation_components