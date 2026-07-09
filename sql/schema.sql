-- Database Schema for Bharat Opportunity Index (BOI)

CREATE TABLE IF NOT EXISTS Districts (
    district_id TEXT PRIMARY KEY,
    district_name TEXT NOT NULL,
    state_name TEXT NOT NULL,
    population INTEGER,
    cluster_id INTEGER,
    cluster_name TEXT,
    opportunity_score REAL
);

CREATE TABLE IF NOT EXISTS Healthcare (
    district_id TEXT PRIMARY KEY,
    hospital_beds INTEGER,
    doctors INTEGER,
    phcs INTEGER,
    vaccination_rate REAL,
    mortality_rate REAL,
    healthcare_score REAL,
    FOREIGN KEY (district_id) REFERENCES Districts(district_id)
);

CREATE TABLE IF NOT EXISTS Education (
    district_id TEXT PRIMARY KEY,
    literacy_rate REAL,
    enrollment_rate REAL,
    dropout_rate REAL,
    schools INTEGER,
    teachers INTEGER,
    education_score REAL,
    FOREIGN KEY (district_id) REFERENCES Districts(district_id)
);

CREATE TABLE IF NOT EXISTS Infrastructure (
    district_id TEXT PRIMARY KEY,
    electricity_coverage REAL,
    road_connectivity REAL,
    water_coverage REAL,
    internet_penetration REAL,
    infrastructure_score REAL,
    FOREIGN KEY (district_id) REFERENCES Districts(district_id)
);

CREATE TABLE IF NOT EXISTS Economy (
    district_id TEXT PRIMARY KEY,
    per_capita_income REAL,
    employment_rate REAL,
    economy_score REAL,
    FOREIGN KEY (district_id) REFERENCES Districts(district_id)
);

CREATE TABLE IF NOT EXISTS Digital_Women (
    district_id TEXT PRIMARY KEY,
    smartphones_per_100 INTEGER,
    digital_score REAL,
    women_workforce_participation REAL,
    maternal_health_index REAL,
    women_development_score REAL,
    FOREIGN KEY (district_id) REFERENCES Districts(district_id)
);
