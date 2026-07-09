import sqlite3
import pandas as pd
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def setup_database(db_path: str, schema_path: str):
    """Initializes the SQLite database with the schema."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
        
    cursor.executescript(schema_sql)
    conn.commit()
    conn.close()
    logging.info(f"Database setup complete at {db_path}")

def load_data_to_db(df: pd.DataFrame, db_path: str):
    """
    Loads a merged dataframe into respective normalized tables based on columns.
    This is a simplified version; in reality, we map df columns to expected DB columns.
    """
    conn = sqlite3.connect(db_path)
    
    # Needs actual logic to slice `df` into Districts, Healthcare, Education etc. once we know the column names.
    # For now, if we have a flat table from Pandas, we can just save it as one unified view 
    # to make the Dashboard queries easy, OR map it rigorously to the DB tables.
    
    # As a fallback/placeholder, we save the entire main view:
    df.to_sql('Master_BOI_Data', conn, if_exists='replace', index=False)
    logging.info(f"Loaded {len(df)} rows into Master_BOI_Data table.")
    
    conn.close()

if __name__ == "__main__":
    # Example Usage
    # setup_database('../sql/boi_mvp.db', '../sql/schema.sql')
    # df = pd.read_csv('../data/processed_with_ml.csv')
    # load_data_to_db(df, '../sql/boi_mvp.db')
    pass
