import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "Billionaires.tsv"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"
DB_PATH = ROOT / "billionaires.db"

# Ler e limpar o dataset original
df = pd.read_csv(DATA_PATH, sep="\t")

df["gdp_country"] = (
    df["gdp_country"]
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
    .astype("Int64")
)
df["birthDate"] = pd.to_datetime(
    df["birthDate"], format="%m/%d/%Y %H:%M"
).dt.strftime("%Y-%m-%d")
df["selfMade"] = df["selfMade"].astype(int)

# Corrigir regioes dos estados (usar a regiao mais frequente + corrigir Wyoming)
state_regions = (
    df.dropna(subset=["state", "residenceStateRegion"])
    .groupby("state")["residenceStateRegion"]
    .agg(lambda s: s.mode().iloc[0])
)
state_regions.loc["Wyoming"] = "West"

# Separar fontes de riqueza (estao separadas por virgula) e uniformizar texto
df["source"] = df["source"].apply(
    lambda x: [s.strip().lower() for s in x.split(",") if s.strip()]
)

df = df.astype(object).where(pd.notna(df), None)

# Recriar base de dados a partir do schema.sql
if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("PRAGMA foreign_keys = ON;")
cur.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

# 1. countries
country_cols = [
    "cpi_country", "cpi_change_country", "gdp_country",
    "gross_tertiary_education_enrollment", "gross_primary_education_enrollment_country",
    "life_expectancy_country", "tax_revenue_country_country",
    "total_tax_rate_country", "population_country",
    "latitude_country", "longitude_country",
]
country_data = df.groupby("country")[country_cols].first()
country_data = country_data.astype(object).where(pd.notna(country_data), None)

countries = sorted(pd.concat([df["country"], df["countryOfCitizenship"]]).dropna().unique())
for country in countries:
    indicators = tuple(country_data.loc[country]) if country in country_data.index else (None,) * 11
    cur.execute(
        """
        INSERT INTO countries (
            name, cpi, cpi_change, gdp_usd,
            tertiary_education_pct, primary_education_pct, life_expectancy,
            tax_revenue_pct, total_tax_rate_pct, population, latitude, longitude
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (country, *indicators),
    )

country_ids = dict(cur.execute("SELECT name, country_id FROM countries").fetchall())

# 2. states
for state, region in state_regions.items():
    cur.execute(
        "INSERT INTO states (name, region, country_id) VALUES (?, ?, ?)",
        (state, region, country_ids["United States"]),
    )

# 3. industries, organizations e wealth_sources
for industry in sorted(df["industries"].dropna().unique()):
    cur.execute("INSERT INTO industries (name) VALUES (?)", (industry,))

for org in sorted(df["organization"].dropna().unique()):
    cur.execute("INSERT INTO organizations (name) VALUES (?)", (org,))

for source in sorted(df["source"].explode().unique()):
    cur.execute("INSERT INTO wealth_sources (name) VALUES (?)", (source,))

state_ids = dict(cur.execute("SELECT name, state_id FROM states").fetchall())
industry_ids = dict(cur.execute("SELECT name, industry_id FROM industries").fetchall())
org_ids = dict(cur.execute("SELECT name, organization_id FROM organizations").fetchall())
source_ids = dict(cur.execute("SELECT name, source_id FROM wealth_sources").fetchall())

# 4. billionaires e billionaire_sources
for idx, row in df.iterrows():
    billionaire_id = idx + 1
    cur.execute(
        """
        INSERT INTO billionaires (
            billionaire_id, rank, net_worth_million, full_name, first_name, last_name,
            age, birth_date, gender, self_made, status, title, residence_city,
            citizenship_country_id, residence_country_id, residence_state_id,
            industry_id, organization_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            billionaire_id, row["rank"], row["finalWorth"], row["personName"],
            row["firstName"], row["lastName"], row["age"], row["birthDate"],
            row["gender"], row["selfMade"], row["status"], row["title"], row["city"],
            country_ids[row["countryOfCitizenship"]],
            country_ids.get(row["country"]),
            state_ids.get(row["state"]),
            industry_ids[row["industries"]],
            org_ids.get(row["organization"]),
        ),
    )

    for source in sorted(set(row["source"])):
        cur.execute(
            "INSERT INTO billionaire_sources (billionaire_id, source_id) VALUES (?, ?)",
            (billionaire_id, source_ids[source]),
        )

# Validacao basica
fk_errors = cur.execute("PRAGMA foreign_key_check").fetchall()
if fk_errors:
    raise ValueError(f"Erros de chaves estrangeiras: {fk_errors}")

if cur.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
    raise ValueError("Erro na integridade da base de dados.")

tables = [
    "countries", "states", "industries", "organizations",
    "wealth_sources", "billionaires", "billionaire_sources",
]
for table in tables:
    count = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {count}")

conn.commit()
conn.close()
print("Base de dados criada com sucesso.")
