import pandas as pd
import numpy as np
import logging
from sklearn.preprocessing import MinMaxScaler
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def normalize_column(series: pd.Series, inverse: bool = False) -> pd.Series:
    """Normalizes a pandas series to a 0-100 scale, handling dirty strings."""
    # Clean dirty strings like '(64.2)' or '*'
    clean_series = pd.to_numeric(series.astype(str).str.replace(r'[\(\)]', '', regex=True).str.replace('*', '', regex=False), errors='coerce')
    clean_series = clean_series.fillna(clean_series.median()) # Impute any newly created NaNs
    
    scaler = MinMaxScaler(feature_range=(0, 100))
    # Reshape for sklearn
    values_scaled = scaler.fit_transform(clean_series.values.reshape(-1, 1)).flatten()
    
    if inverse:
        # If lower raw value is better, invert the normalized score (so lower raw = higher score)
        values_scaled = 100 - values_scaled
        
    return pd.Series(values_scaled, index=series.index)

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Takes the merged raw data and outputs normalized pillar scores and the opportunity score."""
    df_out = df.copy()
    
    # Pillar 1: Healthcare (25%)
    hc_cols = [
        'Institutional births (in the 5 years before the survey) (%)',
        "Children age 12-23 months fully vaccinated based on information from either vaccination card or mother's recall11 (%)",
        "All women age 15-49 years who are anaemic22 (%)" # Inverse
    ]
    # Check if cols exist, otherwise use fallback logic
    available_hc = [c for c in hc_cols if c in df.columns]
    if len(available_hc) > 0:
        hc_scores = []
        for col in available_hc:
            is_inverse = 'anaemic' in col.lower()
            hc_scores.append(normalize_column(df[col], inverse=is_inverse))
        df_out['healthcare_score'] = pd.concat(hc_scores, axis=1).mean(axis=1)
    else:
        df_out['healthcare_score'] = 50.0

    # Pillar 2: Education (25%)
    ed_cols = [
        'Women (age 15-49) who are literate4 (%)',
        'Women (age 15-49)  with 10 or more years of schooling (%)'
    ]
    available_ed = [c for c in ed_cols if c in df.columns]
    if len(available_ed) > 0:
        ed_scores = [normalize_column(df[col]) for col in available_ed]
        df_out['education_score'] = pd.concat(ed_scores, axis=1).mean(axis=1)
    else:
        df_out['education_score'] = 50.0

    # Pillar 3: Infrastructure (20%)
    infra_cols = [
        'Population living in households with electricity (%)',
        'Population living in households with an improved drinking-water source1 (%)',
        'Population living in households that use an improved sanitation facility2 (%)',
        'Households using clean fuel for cooking3 (%)'
    ]
    available_infra = [c for c in infra_cols if c in df.columns]
    if len(available_infra) > 0:
        in_scores = [normalize_column(df[col]) for col in available_infra]
        df_out['infrastructure_score'] = pd.concat(in_scores, axis=1).mean(axis=1)
    else:
        df_out['infrastructure_score'] = 50.0

    # Pillar 4: Economy (15%)
    eco_col = 'Per capita Income In Rs_2019_20_At Current Prices 2019_20'
    if eco_col in df.columns:
        df_out['economy_score'] = normalize_column(df[eco_col])
    else:
        df_out['economy_score'] = 50.0

    # Pillar 5: Digital (10%)
    dig_col = 'Teledensity (%) - Total'
    if dig_col in df.columns:
        df_out['digital_score'] = normalize_column(df[dig_col])
    else:
        df_out['digital_score'] = 50.0

    # Pillar 6: Women Development (5%)
    wm_cols = [
        'Women age 15-24 years who use hygienic methods of protection during their menstrual period5 (%)',
        'Women age 20-24 years married before age 18 years (%)' # Inverse
    ]
    available_wm = [c for c in wm_cols if c in df.columns]
    if len(available_wm) > 0:
        wm_scores = []
        for col in available_wm:
            is_inverse = 'married' in col.lower()
            wm_scores.append(normalize_column(df[col], inverse=is_inverse))
        df_out['women_development_score'] = pd.concat(wm_scores, axis=1).mean(axis=1)
    else:
        df_out['women_development_score'] = 50.0

    # Calculate global Opportunity Score
    weights = {
        'education_score': 0.25,
        'healthcare_score': 0.25,
        'infrastructure_score': 0.20,
        'economy_score': 0.15,
        'digital_score': 0.10,
        'women_development_score': 0.05
    }
    
    df_out['opportunity_score'] = 0.0
    for col, w in weights.items():
        df_out['opportunity_score'] += df_out[col] * w

    logging.info("Features engineered successfully.")
    
    # Let's retain some base columns for the Dashboard:
    keep_cols = [
        'District Names', 'join_district', 'State/UT', 'join_state',
        'opportunity_score', 'education_score', 'healthcare_score', 
        'infrastructure_score', 'economy_score', 'digital_score', 'women_development_score'
    ]
    
    # Also keep the actual raw columns used in case we want to show them in the dashboard
    final_cols = list(set([c for c in keep_cols if c in df_out.columns] + available_hc + available_ed + available_infra + available_wm))
    if eco_col in df_out.columns: final_cols.append(eco_col)
    if dig_col in df_out.columns: final_cols.append(dig_col)
    
    return df_out[final_cols]

def run_feature_pipeline(input_csv: str, output_csv: str):
    df = pd.read_csv(input_csv)
    df_scored = engineer_features(df)
    
    out_path = Path(output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df_scored.to_csv(out_path, index=False)
    
    logging.info(f"Final scored dataset saved to {output_csv}")
    return df_scored

if __name__ == "__main__":
    # Example usage:
    # run_feature_pipeline('../data/master_merged.csv', '../data/processed_with_scores.csv')
    pass
