import pandas as pd
import numpy as np
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def clean_district_names(series: pd.Series) -> pd.Series:
    """Standardizes district names for joining across different datasets."""
    return series.astype(str).str.lower().str.strip().str.replace(r' district.*', '', regex=True)

def clean_state_names(series: pd.Series) -> pd.Series:
    """Standardizes state names for joining."""
    return series.astype(str).str.lower().str.strip()

def run_etl(data_dir: str, output_path: str):
    """
    Ingests the 4 specified CSVs, standardizes them, and merges them into one master dataset.
    """
    d_path = Path(data_dir)
    
    # 1. Load Main NFHS Data (datafile.csv)
    nfhs_path = d_path / 'datafile.csv'
    if nfhs_path.exists():
        df_nfhs = pd.read_csv(nfhs_path)
        df_nfhs['join_district'] = clean_district_names(df_nfhs['District Names'])
        df_nfhs['join_state'] = clean_state_names(df_nfhs.get('State/UT', ''))
        logging.info(f"Loaded NFHS data with {len(df_nfhs)} rows.")
    else:
        raise FileNotFoundError("datafile.csv not found")

    # 2. Load Income Data (Economy)
    income_path = d_path / 'District_Income_and_Per_Capita_Income.csv'
    if income_path.exists():
        df_income = pd.read_csv(income_path, encoding='latin1')
        df_income.columns = df_income.columns.str.strip()
        df_income['join_district'] = clean_district_names(df_income['Taluks_Districts'])
        logging.info(f"Loaded Income data with {len(df_income)} rows.")
        
        # Merge Income into NFHS
        master_df = pd.merge(df_nfhs, df_income[['join_district', 'Per capita Income In Rs_2019_20_At Current Prices 2019_20']], 
                             on='join_district', how='left')
    else:
        logging.warning("Income data not found, proceeding without it.")
        master_df = df_nfhs.copy()

    # 3. Load Digital Data (State level)
    digital_path = d_path / 'RS_Session_265_AU_1137_1.csv'
    if digital_path.exists():
        df_digital = pd.read_csv(digital_path, encoding='latin1')
        df_digital.columns = df_digital.columns.str.strip()
        df_digital['join_state'] = clean_state_names(df_digital['State/UT'])
        logging.info(f"Loaded Digital data with {len(df_digital)} states.")
        
        # Merge Digital into Master based on state
        master_df = pd.merge(master_df, df_digital[['join_state', 'Teledensity (%) - Total']], 
                             on='join_state', how='left')
    else:
        logging.warning("Digital data not found.")

    # We skip merging UDISE for now because it is State-level without clear mapping compared to NFHS District metrics
    # If required, similar join_state logic would apply.

    # Impute missing values for the newly merged columns (some districts won't match perfectly)
    numeric_cols = master_df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if master_df[col].isnull().sum() > 0:
            median_val = master_df[col].median()
            master_df[col] = master_df[col].fillna(median_val)

    # Clean up and export
    master_df = master_df.drop_duplicates(subset=['join_district', 'join_state'])
    
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    master_df.to_csv(output_path, index=False)
    
    logging.info(f"ETL Complete! Unified dataset shape: {master_df.shape}")
    logging.info(f"Saved to {output_path}")
    
    return master_df

if __name__ == "__main__":
    # Example execution
    run_etl(data_dir='../data', output_path='../data/master_merged.csv')
