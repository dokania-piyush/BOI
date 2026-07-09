import logging
from pathlib import Path
from etl_pipeline import run_etl
from feature_engineering import run_feature_pipeline
from ml_models import apply_kmeans_clustering
from db_loader import setup_database, load_data_to_db
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    base_dir = Path(__file__).parent.parent
    data_dir = base_dir / 'data'
    sql_dir = base_dir / 'sql'
    
    # Paths
    merged_csv = data_dir / 'temp_merged.csv'
    scored_csv = data_dir / 'temp_scored.csv'
    db_path = sql_dir / 'boi_mvp.db'
    schema_path = sql_dir / 'schema.sql'
    
    logging.info("=== STARTING BOI PIPELINE ===")
    
    # 1. ETL (Merge the 4 files)
    logging.info("1. Running ETL...")
    run_etl(str(data_dir), str(merged_csv))
    
    # 2. Feature Engineering (Normalize & Score)
    logging.info("2. Engineering Features & Calculating Index...")
    run_feature_pipeline(str(merged_csv), str(scored_csv))
    
    # 3. Machine Learning
    logging.info("3. Applying ML Clustering...")
    df_scored = pd.read_csv(str(scored_csv))
    df_clustered = apply_kmeans_clustering(df_scored, n_clusters=4)
    
    # Prepare mapping for Streamlit
    df_clustered = df_clustered.rename(columns={
        'join_district': 'district_name',
        'join_state': 'state'
    })
    
    # Drop rows without an opportunity score (i.e. those that completely failed joining)
    df_clustered = df_clustered.dropna(subset=['opportunity_score'])
    
    # 4. Save to Database
    logging.info("4. Saving to Database...")
    sql_dir.mkdir(parents=True, exist_ok=True)
    setup_database(str(db_path), str(schema_path))
    load_data_to_db(df_clustered, str(db_path))
    
    logging.info("=== PIPELINE COMPLETE ===")
    logging.info(f"Database ready for Streamlit at {db_path}")

if __name__ == "__main__":
    main()
