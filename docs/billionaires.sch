// Modelo Relacional em 3FN - Billionaires Statistics DB (CC2005)
// Sintaxe dbdia (schema relacional)

table countries (
  _ country_id _ INTEGER,
  name TEXT,
  cpi ? REAL,
  cpi_change ? REAL,
  gdp_usd ? INTEGER,
  tertiary_education_pct ? REAL,
  primary_education_pct ? REAL,
  life_expectancy ? REAL,
  tax_revenue_pct ? REAL,
  total_tax_rate_pct ? REAL,
  population ? INTEGER,
  latitude ? REAL,
  longitude ? REAL
)

table states (
  _ state_id _ INTEGER,
  name TEXT,
  region TEXT,
  country_id INTEGER --> countries.country_id
)

table industries (
  _ industry_id _ INTEGER,
  name TEXT
)

table organizations (
  _ organization_id _ INTEGER,
  name TEXT
)

table wealth_sources (
  _ source_id _ INTEGER,
  name TEXT
)

table billionaires (
  _ billionaire_id _ INTEGER,
  rank INTEGER,
  net_worth_million INTEGER,
  full_name TEXT,
  first_name ? TEXT,
  last_name TEXT,
  age ? INTEGER,
  birth_date ? TEXT,
  gender TEXT,
  self_made INTEGER,
  status TEXT,
  title ? TEXT,
  residence_city ? TEXT,
  citizenship_country_id INTEGER --> countries.country_id,
  residence_country_id ? INTEGER --> countries.country_id,
  residence_state_id ? INTEGER --> states.state_id,
  industry_id INTEGER --> industries.industry_id,
  organization_id ? INTEGER --> organizations.organization_id
)

table billionaire_sources (
  _ billionaire_id _ INTEGER --> billionaires.billionaire_id,
  _ source_id _ INTEGER --> wealth_sources.source_id
)
