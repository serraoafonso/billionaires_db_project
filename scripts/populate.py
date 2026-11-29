import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = ROOT / "data" / "Billionaires.tsv"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"
DB_PATH = ROOT / "billionaires.db"

# Leitura do dataset original
df = pd.read_csv(DATA_PATH, sep="\t")

print("Dimensões do dataset:", df.shape)
print("Linhas duplicadas:", df.duplicated().sum())
print("\nValores em falta por coluna:")
print(df.isna().sum())

# Limpeza do PIB dos países
df["gdp_country"] = (
    df["gdp_country"]
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
    .astype("Int64")
)

# Conversão das datas de nascimento
df["birthDate"] = pd.to_datetime(
    df["birthDate"],
    format="%m/%d/%Y %H:%M"
).dt.strftime("%Y-%m-%d")

# Conversão dos valores booleanos
df["selfMade"] = df["selfMade"].astype(int)

# Determinar a região mais frequente de cada estado
state_regions = (
    df.dropna(subset=["state", "residenceStateRegion"])
    .groupby("state")["residenceStateRegion"]
    .agg(lambda x: x.mode().iloc[0])
)

# Corrigir a região incorreta do Wyoming
state_regions.loc["Wyoming"] = "West"
# Corrigir as regiões dos estados
df["residenceStateRegion"] = df["state"].map(state_regions)

# Separar e uniformizar as fontes de riqueza
df["source"] = df["source"].apply(
    lambda x: [
        source.strip().lower()
        for source in x.split(",")
        if source.strip()
    ]
)

# Preparar valores em falta para SQLite
df = df.astype(object).where(pd.notna(df), None)

# Preparar valores em falta para SQLite
df = df.astype(object).where(pd.notna(df), None)

# Criar uma nova base de dados
if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Ativar as chaves estrangeiras
cursor.execute("PRAGMA foreign_keys = ON;")

# Criar as tabelas através do schema.sql
cursor.executescript(
    SCHEMA_PATH.read_text(encoding="utf-8")
)

# Obter todos os países sem duplicados
countries = pd.concat([
    df["country"],
    df["countryOfCitizenship"]
]).dropna().unique()

countries = sorted(countries)

# Colunas com os indicadores dos países
country_columns = [
    "cpi_country",
    "cpi_change_country",
    "gdp_country",
    "gross_tertiary_education_enrollment",
    "gross_primary_education_enrollment_country",
    "life_expectancy_country",
    "tax_revenue_country_country",
    "total_tax_rate_country",
    "population_country",
    "latitude_country",
    "longitude_country"
]

# Obter os indicadores por país de residência
country_data = df.groupby("country")[country_columns].first()

country_data = country_data.astype(object).where(
    pd.notna(country_data), None
)

# Povoar a tabela countries
for country in countries:

    if country in country_data.index:
        indicators = tuple(country_data.loc[country])
    else:
        indicators = (None,) * 11

    cursor.execute("""
        INSERT INTO countries (
            name,
            cpi,
            cpi_change,
            gdp_usd,
            tertiary_education_pct,
            primary_education_pct,
            life_expectancy,
            tax_revenue_pct,
            total_tax_rate_pct,
            population,
            latitude,
            longitude
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (country, *indicators))

# Guardar os identificadores dos países
country_ids = dict(cursor.execute(
    "SELECT name, country_id FROM countries"
).fetchall())

# Povoar a tabela states
for state, region in state_regions.items():

    cursor.execute("""
        INSERT INTO states (name, region, country_id)
        VALUES (?, ?, ?)
    """, (state, region, country_ids["United States"]))

# Povoar a tabela industries
industries = sorted(df["industries"].dropna().unique())

for industry in industries:
    cursor.execute("""
        INSERT INTO industries (name)
        VALUES (?)
    """, (industry,))

# Povoar a tabela organizations
organizations = sorted(df["organization"].dropna().unique())

for organization in organizations:
    cursor.execute("""
        INSERT INTO organizations (name)
        VALUES (?)
    """, (organization,))

# Povoar a tabela wealth_sources
wealth_sources = sorted(df["source"].explode().unique())

for source in wealth_sources:
    cursor.execute("""
        INSERT INTO wealth_sources (name)
        VALUES (?)
    """, (source,))

# Guardar os identificadores das tabelas
state_ids = dict(cursor.execute(
    "SELECT name, state_id FROM states"
).fetchall())

industry_ids = dict(cursor.execute(
    "SELECT name, industry_id FROM industries"
).fetchall())

organization_ids = dict(cursor.execute(
    "SELECT name, organization_id FROM organizations"
).fetchall())

source_ids = dict(cursor.execute(
    "SELECT name, source_id FROM wealth_sources"
).fetchall())

# Povoar a tabela billionaires
for index, row in df.iterrows():

    cursor.execute("""
        INSERT INTO billionaires (
            billionaire_id,
            rank,
            net_worth_million,
            full_name,
            first_name,
            last_name,
            age,
            birth_date,
            gender,
            self_made,
            status,
            title,
            residence_city,
            citizenship_country_id,
            residence_country_id,
            residence_state_id,
            industry_id,
            organization_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        index + 1,
        row["rank"],
        row["finalWorth"],
        row["personName"],
        row["firstName"],
        row["lastName"],
        row["age"],
        row["birthDate"],
        row["gender"],
        row["selfMade"],
        row["status"],
        row["title"],
        row["city"],
        country_ids[row["countryOfCitizenship"]],
        country_ids.get(row["country"]),
        state_ids.get(row["state"]),
        industry_ids[row["industries"]],
        organization_ids.get(row["organization"])
    ))

# Povoar a tabela billionaire_sources
for index, row in df.iterrows():

    billionaire_id = index + 1

    for source in sorted(set(row["source"])):

        cursor.execute("""
            INSERT INTO billionaire_sources (
                billionaire_id,
                source_id
            )
            VALUES (?, ?)
        """, (
            billionaire_id,
            source_ids[source]
        ))

# Validar a integridade referencial
errors = cursor.execute(
    "PRAGMA foreign_key_check"
).fetchall()

if errors:
    raise ValueError(f"Erros de chaves estrangeiras: {errors}")

print("\nIntegridade referencial: OK")

# Validar a integridade da base de dados
integrity = cursor.execute(
    "PRAGMA integrity_check"
).fetchone()[0]

if integrity != "ok":
    raise ValueError(integrity)

print("Integridade da base de dados: OK")

# Confirmar que todos os bilionários foram importados
total = cursor.execute(
    "SELECT COUNT(*) FROM billionaires"
).fetchone()[0]

if total != len(df):
    raise ValueError("O número de bilionários não corresponde ao dataset.")

print("Todos os bilionários foram importados: OK")

# Verificar bilionários sem fontes de riqueza
missing_sources = cursor.execute("""
    SELECT COUNT(*)
    FROM billionaires b
    WHERE NOT EXISTS (
        SELECT 1
        FROM billionaire_sources bs
        WHERE bs.billionaire_id = b.billionaire_id
    )
""").fetchone()[0]

if missing_sources != 0:
    raise ValueError("Existem bilionários sem fontes de riqueza.")

print("Todos os bilionários têm fontes de riqueza: OK")

# Apresentar as contagens finais
tables = [
    "countries",
    "states",
    "industries",
    "organizations",
    "wealth_sources",
    "billionaires",
    "billionaire_sources"
]

print("\nRegistos por tabela:")

for table in tables:
    count = cursor.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count}")

# Guardar e fechar a base de dados
conn.commit()
conn.close()

print("\nBase de dados criada com sucesso!")