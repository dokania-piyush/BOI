import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import numpy as np
import google.generativeai as genai

# Set page config
st.set_page_config(
    page_title="Bharat Opportunity Index",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---- STYLES ----
st.markdown("""
<style>
    .kpi-card {
        background-color: #f8f9fa;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        text-align: center;
        margin-bottom: 20px;
    }
    .kpi-title {
        font-size: 1.1rem;
        color: #6c757d;
        margin-bottom: 10px;
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: bold;
        color: #2b2d42;
    }
</style>
""", unsafe_allow_html=True)

# ---- DATA LOADING ----
@st.cache_data
def load_data():
    """Loads data from the SQLite database or returns dummy data if empty."""
    db_path = Path(__file__).parent.parent / "sql" / "boi_mvp.db"
    
    if db_path.exists():
        try:
            conn = sqlite3.connect(db_path)
            # Assuming we load from a master view or table
            df = pd.read_sql("SELECT * FROM Master_BOI_Data", conn)
            conn.close()
            if not df.empty:
                return df
        except Exception as e:
            st.sidebar.warning(f"Could not load from DB: {e}. generating dummy data.")
            
    # Dummy data generator for UI development if DB is empty or missing
    districts_up_bihar = [
        "Lucknow", "Kanpur", "Varanasi", "Agra", "Prayagraj", 
        "Patna", "Gaya", "Bhagalpur", "Muzaffarpur", "Purnia"
    ]
    np.random.seed(42)
    
    data = {
        'district_name': districts_up_bihar,
        'state': ['UP']*5 + ['Bihar']*5,
        'opportunity_score': np.random.uniform(30, 85, 10).round(1),
        'education_score': np.random.uniform(20, 90, 10).round(1),
        'healthcare_score': np.random.uniform(15, 85, 10).round(1),
        'infrastructure_score': np.random.uniform(40, 95, 10).round(1),
        'cluster_name': np.random.choice(['Highly Developed', 'Education Poor', 'Healthcare Poor', 'Average'], 10)
    }
    return pd.DataFrame(data)

df = load_data()

# ---- SIDEBAR ----
st.sidebar.title("BOI Filters")
states = st.sidebar.multiselect("Select State", df['state'].unique(), default=df['state'].unique())
filtered_df = df[df['state'].isin(states)]

st.sidebar.markdown("---")
st.sidebar.subheader("AI Configuration")
api_key = st.sidebar.text_input("Gemini API Key", type="password", help="Enter your Gemini API key to enable Generative AI Recommendations.")

if api_key:
    genai.configure(api_key=api_key)

# ---- MAIN LAYOUT ----
st.title("Bharat Opportunity Index (BOI)")
st.subheader("Decision Intelligence Platform for District-Level Development")

st.markdown("""
**What is BOI?**  
The Bharat Opportunity Index is an AI-powered system designed to answer a single question: *"Where should we invest next?"* By unifying fragmented public datasets (NFHS, Income, UDISE) into one centralized view, it helps policymakers and CSR leaders quickly identify regions that are lagging in core developmental areas.

**How is Criticality (Opportunity Score) Decided?**  
Every district is assigned an Opportunity Score from **0 to 100** based on a weighted composite index of 6 critical pillars. **Lower scores indicate higher criticality and greater need for government intervention:**
* 🎓 **Education (25%)**: Literacy rates and years of schooling.
* 🏥 **Healthcare (25%)**: Institutional births, vaccination rates, and anemia prevalence.
* 🏗️ **Infrastructure (20%)**: Electricity, drinking water, sanitation, and clean fuel coverage.
* 💰 **Economy (15%)**: Per capita income.
* 📱 **Digital (10%)**: Teledensity inherited from state penetration.
* 👩‍👧 **Women Development (5%)**: Menstrual hygiene and maternal marriage age indicators.
---
""")

# ---- KPIs ----
col1, col2, col3, col4 = st.columns(4)

most_developed_district = filtered_df.loc[filtered_df['opportunity_score'].idxmax()]['district_name']
most_critical_district = filtered_df.loc[filtered_df['opportunity_score'].idxmin()]['district_name']
avg_score = filtered_df['opportunity_score'].mean().round(1)

with col1:
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">Average Opportunity Score</div>
            <div class="kpi-value">{avg_score}</div>
        </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">Most Critical District</div>
            <div class="kpi-value">{most_critical_district}</div>
        </div>
    """, unsafe_allow_html=True)
with col3:
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">Most Developed District</div>
            <div class="kpi-value">{most_developed_district}</div>
        </div>
    """, unsafe_allow_html=True)
with col4:
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">Districts Analyzed</div>
            <div class="kpi-value">{len(filtered_df)}</div>
        </div>
    """, unsafe_allow_html=True)

import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
import time

@st.cache_data
def get_and_plot_top_10_map(df):
    top_10 = df.sort_values('opportunity_score', ascending=True).head(10)
    
    geolocator = Nominatim(user_agent="boi_dashboard_mapper")
    coords = []
    
    for idx, row in top_10.iterrows():
        query = f"{row['district_name']}, {row['state']}, India"
        try:
            location = geolocator.geocode(query, timeout=5)
            if location:
                coords.append({
                    "district": row['district_name'], 
                    "score": round(row['opportunity_score'], 1),
                    "weakest": row[['education_score', 'healthcare_score', 'infrastructure_score']].astype(float).idxmin().split('_')[0].title(),
                    "lat": location.latitude, 
                    "lon": location.longitude
                })
            time.sleep(0.5) # respect Nominatim rate limit
        except Exception:
            pass
            
    m = folium.Map(location=[22.0, 79.0], zoom_start=5, tiles="CartoDB positron")
    
    for c in coords:
        if c['lat'] and c['lon']:
            popup_html = f"<b>{c['district']}</b><br>Score: {c['score']}<br>Critical Area: {c['weakest']}"
            folium.Marker(
                [c['lat'], c['lon']], 
                popup=popup_html, 
                icon=folium.Icon(color="red", icon="info-sign")
            ).add_to(m)
            
    return m

# ---- TABS ----
tab1, tab2, tab3, tab4 = st.tabs(["Overview & Clusters", "Education", "Healthcare", "AI Recommendations"])

with tab1:
    st.markdown("### 🗺️ Top 10 Critical Districts (Geospatial View)")
    st.info("The map zeroes in on the top 10 districts in your filtered state(s) that require the most urgent investment.")
    
    with st.spinner("Geocoding districts via OpenStreetMap (only takes 3s on first load)..."):
        folium_map = get_and_plot_top_10_map(filtered_df)
        st_folium(folium_map, width=1000, height=450)
        
    st.markdown("---")
    st.markdown("### District Opportunity Ranking")
    fig = px.bar(
        filtered_df.sort_values('opportunity_score', ascending=True), 
        x='opportunity_score', 
        y='district_name', 
        color='state',
        orientation='h',
        title="Opportunity Score by District"
    )
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("### District Segmentation (Clustering)")
    fig2 = px.scatter(
        filtered_df, 
        x='education_score', 
        y='healthcare_score', 
        color='cluster_name',
        size='opportunity_score',
        hover_name='district_name',
        title="District Clusters (Education vs Healthcare)"
    )
    st.plotly_chart(fig2, use_container_width=True)

with tab2:
    st.markdown("### Education Distribution")
    fig = px.box(filtered_df, x="state", y="education_score", color="state")
    st.plotly_chart(fig, use_container_width=True)
    
with tab3:
    st.markdown("### Healthcare Distribution")
    fig = px.histogram(filtered_df, x="healthcare_score", color="state", nbins=10)
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.markdown("### Generative AI Investment Pitch")
    st.info("Select a district and use Google Gemini to generate a tailored, persuasive investment recommendation based on the data.")
    
    selected_district = st.selectbox("Select District:", filtered_df['district_name'].sort_values())
    
    if st.button("Generate AI Policy Pitch"):
        if not api_key:
            st.error("Please enter a Gemini API Key in the sidebar first!")
        else:
            with st.spinner(f"Analyzing data for {selected_district}..."):
                # Get district data
                dist_data = filtered_df[filtered_df['district_name'] == selected_district].iloc[0]
                
                # Lowest score area
                min_score_col = dist_data[['education_score', 'healthcare_score', 'infrastructure_score']].astype(float).idxmin()
                area = min_score_col.split('_')[0].title()
                score = round(dist_data[min_score_col], 1)
                
                prompt = (
                    f"You are an expert policy consultant and Decision Intelligence engine. "
                    f"Write a persuasive, 3-sentence investment pitch for the district of {selected_district} in {dist_data['state']}, India. "
                    f"Their overall Opportunity Score is {round(dist_data['opportunity_score'],1)}/100, but their most critical deficiency is in {area} (Score: {score}/100). "
                    f"Based on this, explicitly recommend a targeted intervention or infrastructure project (like building PHCs for healthcare, or schools for education) that CSR leaders or government officials should fund. Be concise and authoritative."
                )
                
                try:
                    model = genai.GenerativeModel('gemini-1.5-flash')
                    response = model.generate_content(prompt)
                    
                    st.success("Analysis Complete!")
                    st.markdown(f"#### Investment Recommendation: {selected_district}")
                    st.write(response.text)
                except Exception as e:
                    st.error(f"API Error. Ensure your API key is correct. Details: {e}")
                    
    st.markdown("---")
    st.markdown("### Rule-Based Fallback")
    
    # Original fallback logic
    recs = []
    for _, row in filtered_df.iterrows():
        min_score_col = row[['education_score', 'healthcare_score', 'infrastructure_score']].astype(float).idxmin()
        if min_score_col == 'education_score':
            action = "Build Schools / Teacher Recruitment Drive"
            area = "Education"
        elif min_score_col == 'healthcare_score':
            action = "Build PHCs / Allocate Medical Supplies"
            area = "Healthcare"
        else:
            action = "Road Construction / Water Supply (JJM)"
            area = "Infrastructure"
            
        recs.append({
            "District": row['district_name'],
            "Opportunity Score": row['opportunity_score'],
            "Weakest Area": area,
            "Suggested Investment": action
        })
        
    rec_df = pd.DataFrame(recs).sort_values("Opportunity Score", ascending=True)
    
    with st.expander("View Rule-Based Recommendations Matrix (All Districts)"):
        st.dataframe(
            rec_df.style.highlight_min(subset=["Opportunity Score"], color="lightcoral"),
            use_container_width=True,
            hide_index=True
        )
