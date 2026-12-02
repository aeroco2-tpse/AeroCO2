import pandas as pd
from pathlib import Path

def load_cabin_components(path: str | Path) -> pd.DataFrame:
    #try to read the file and check whether the file is separated by \t or ,
    try:
        df = pd.read_csv(path, sep="\t") 
        if len(df.columns) < 5:
            df = pd.read_csv(path, sep=",")
    except:
        df = pd.read_csv(path, sep=",")
    
    df.columns = df.columns.str.strip()
    
    components = ["ife_seat_display", "oven", "galley_chiller", "water_boiler", "cabin_lighting", "in_seat_power"]
    df = df[df["component"].isin(components)].copy()
    
    #rename
    df = df.rename(columns={"count_per_basis": "count"})
        
    df["duty_cycle"] = df["duty_cycle"] / 100.0
    
    df["reduction_factor"] = pd.to_numeric(df["reduction_factor"], errors="coerce").fillna(0.0)
    
    columns_needed = ["component", "power", "count", "duty_cycle", "reduction_factor"]
    return df[columns_needed].reset_index(drop=True)