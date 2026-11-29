PRAGMA foreign_keys = ON;
CREATE TABLE countries (
    country_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    cpi REAL CHECK (cpi >= 0),
    cpi_change REAL,
    gdp_usd INTEGER CHECK (gdp_usd >= 0),
    tertiary_education_pct REAL CHECK (tertiary_education_pct >= 0),
    primary_education_pct REAL CHECK (primary_education_pct >= 0),
    life_expectancy REAL CHECK (life_expectancy >= 0),
    tax_revenue_pct REAL CHECK (tax_revenue_pct >= 0),
    total_tax_rate_pct REAL CHECK (total_tax_rate_pct >= 0),
    population INTEGER CHECK (population >= 0),
    latitude REAL CHECK (latitude BETWEEN -90 AND 90),
    longitude REAL CHECK (longitude BETWEEN -180 AND 180)
);

CREATE TABLE states (
    state_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    region TEXT NOT NULL CHECK (
        region IN ('West', 'South', 'Northeast', 
                   'Midwest', 'U.S. Territories')
    ),
    country_id INTEGER NOT NULL,
    FOREIGN KEY (country_id) REFERENCES countries(country_id)
);

CREATE TABLE industries (
    industry_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE organizations (
    organization_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE wealth_sources (
    source_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE billionaires (
    billionaire_id INTEGER PRIMARY KEY,
    rank INTEGER NOT NULL CHECK (rank > 0),
    net_worth_million INTEGER NOT NULL CHECK (net_worth_million >= 0),
    full_name TEXT NOT NULL,
    first_name TEXT,
    last_name TEXT NOT NULL,
    age INTEGER CHECK (age >= 0),
    birth_date TEXT,
    gender TEXT NOT NULL CHECK (gender IN ('M', 'F')),
    self_made INTEGER NOT NULL CHECK (self_made IN (0, 1)),
    status TEXT NOT NULL CHECK (
        status IN ('U', 'D', 'E', 'N', 'R', 'Split Family Fortune')
    ),
    title TEXT,
    residence_city TEXT,
    citizenship_country_id INTEGER NOT NULL,
    residence_country_id INTEGER,
    residence_state_id INTEGER,
    industry_id INTEGER NOT NULL,
    organization_id INTEGER,

    FOREIGN KEY (citizenship_country_id) REFERENCES countries(country_id),
    FOREIGN KEY (residence_country_id) REFERENCES countries(country_id),
    FOREIGN KEY (residence_state_id) REFERENCES states(state_id),
    FOREIGN KEY (industry_id) REFERENCES industries(industry_id),
    FOREIGN KEY (organization_id) REFERENCES organizations(organization_id)
);

CREATE TABLE billionaire_sources (
    billionaire_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,

    PRIMARY KEY (billionaire_id, source_id),
    FOREIGN KEY (billionaire_id) REFERENCES billionaires(billionaire_id),
    FOREIGN KEY (source_id) REFERENCES wealth_sources(source_id)
);