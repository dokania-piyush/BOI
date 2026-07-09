import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def apply_kmeans_clustering(df: pd.DataFrame, n_clusters: int = 4) -> pd.DataFrame:
    """
    Applies K-Means clustering to segment districts based on their pillar scores.
    """
    # Try to identify the score columns
    score_cols = [col for col in df.columns if 'score' in col.lower() and col != 'opportunity_score']
    
    if len(score_cols) < 2:
        logging.warning("Not enough score columns found for clustering. Returning original df.")
        return df

    # Drop rows with NaNs in score columns for clustering
    df_clean = df.dropna(subset=score_cols).copy()
    
    if len(df_clean) < n_clusters:
        logging.warning("Not enough data points for clustering.")
        return df
        
    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(df_clean[score_cols])
    
    try:
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init='auto')
        df_clean['cluster_id'] = kmeans.fit_predict(scaled_data)
        cluster_centers = pd.DataFrame(scaler.inverse_transform(kmeans.cluster_centers_), columns=score_cols)
    except Exception as e:
        logging.warning(f"KMeans failed (likely threadpoolctl MacOS bug): {e}. Assigning default cluster.")
        df_clean['cluster_id'] = 0
        cluster_centers = pd.DataFrame([scaled_data.mean(axis=0)], columns=score_cols)
    
    # Simple logic mapping (this can be optimized later)
    cluster_names = {}
    for i in range(len(cluster_centers)):
        center = cluster_centers.iloc[i]
        if center.mean() > 70:
            cluster_names[i] = "Highly Developed"
        elif center['education_score'] < 40 if 'education_score' in center else False:
            cluster_names[i] = "Education Poor"
        elif center['healthcare_score'] < 40 if 'healthcare_score' in center else False:
            cluster_names[i] = "Healthcare Poor"
        elif center['infrastructure_score'] < 40 if 'infrastructure_score' in center else False:
            cluster_names[i] = "Infrastructure Poor"
        else:
            cluster_names[i] = f"Cluster {i} Average Profile"
            
    df_clean['cluster_name'] = df_clean['cluster_id'].map(cluster_names)
    
    logging.info("K-Means clustering applied successfully.")
    
    # Merge back to original dataframe
    # We assume 'district' is the primary key
    dist_cols = [c for c in df.columns if 'district' in c.lower()]
    if dist_cols:
        key = dist_cols[0]
        df = df.merge(df_clean[[key, 'cluster_id', 'cluster_name']], on=key, how='left')
    
    return df

def get_feature_importance(df: pd.DataFrame) -> dict:
    """
    Uses Random Forest to calculate feature importance of individual pillars towards the final Opportunity Score.
    This effectively reverse-engineers or validates the weights.
    """
    score_cols = [col for col in df.columns if 'score' in col.lower() and col != 'opportunity_score']
    
    if not score_cols or 'opportunity_score' not in df.columns:
        logging.warning("Required columns missing for Random Forest.")
        return {}

    df_clean = df.dropna(subset=score_cols + ['opportunity_score'])
    X = df_clean[score_cols]
    y = df_clean['opportunity_score']
    
    rf_model = RandomForestRegressor(n_estimators=100, random_state=42)
    rf_model.fit(X, y)
    
    importances = rf_model.feature_importances_
    feature_importance_dict = {score_cols[i]: round(importances[i] * 100, 2) for i in range(len(score_cols))}
    
    sorted_importance = dict(sorted(feature_importance_dict.items(), key=lambda item: item[1], reverse=True))
    
    logging.info("Feature importances calculated:")
    for feature, imp in sorted_importance.items():
        logging.info(f" - {feature}: {imp}%")
        
    return sorted_importance

if __name__ == "__main__":
    pass
