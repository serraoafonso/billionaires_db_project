# 1. Modelação da Base de Dados

## 1.1 Descrição do universo e modelo ER

O projeto usa o *Billionaires Statistics Dataset* (`data/Billionaires.tsv`), com dados da lista da Forbes de 2023 (2.640 registos e 35 colunas). A partir da análise do ficheiro, definimos 6 entidades principais:

- **Bilionários (`Billionaire`):** cada entrada representa um bilionário ou família (ex.: *Bernard Arnault & family*). Como existem nomes repetidos (ex.: dois registos distintos de *Li Li*) e empates no `rank`, criámos um identificador próprio (`billionaire_id`). Guardamos ainda `rank`, `net_worth_million`, `full_name`, `first_name` (opcional, p. ex. *Jay-Z* ou *Rihanna*), `last_name`, `age`, `birth_date`, `gender`, `self_made`, `status`, `title` e `residence_city`.
- **Países (`Country`):** identificados por `country_id` e `name` único, com os 11 indicadores socioeconómicos e geográficos do dataset (`cpi`, `cpi_change`, `gdp_usd`, `tertiary_education_pct`, `primary_education_pct`, `life_expectancy`, `tax_revenue_pct`, `total_tax_rate_pct`, `population`, `latitude` e `longitude`), todos opcionais porque vários países não têm esses dados completos.
- **Estados (`State`):** para os residentes nos EUA, guarda `state_id`, `name` único, `region` e a ligação ao respetivo país (`belongs_to_country`).
- **Indústrias (`Industry`):** setor económico (`industry_id`, `name` único). Cada bilionário pertence a exatamente uma indústria.
- **Organizações (`Organization`):** empresa ou fundação associada (`organization_id`, `name` único), opcional para o bilionário. Mantivemos `title` em `Billionaire` porque há bilionários com título (como *Investor*) sem organização associada.
- **Fontes de riqueza (`WealthSource`):** na coluna original `source`, vários registos têm múltiplas fontes separadas por vírgula (ex.: `"Tesla, SpaceX"`). Separámos as fontes numa entidade própria (`source_id`, `name` único) com relação `M:N` com `Billionaire`.

### Colunas descartadas e mantidas

Removemos 5 colunas redundantes ou irrelevantes para o domínio:
- `category`: tem exatamente os mesmos valores que `industries`.
- `birthYear`, `birthMonth`, `birthDay`: derivam diretamente de `birth_date`.
- `date`: corresponde apenas à data de recolha do ficheiro (4 de abril de 2023).

Mantivemos `age` porque alguns registos têm idade preenchida mas não têm `birth_date`, e deixámos `residence_city` como atributo simples de `Billionaire` porque o dataset não tem atributos próprios para cidades.

### Relacionamentos

- `has_citizenship` (`Billionaire` N : 1 `Country`) - participação total em `Billionaire`, parcial em `Country`.
- `resides_in_country` (`Billionaire` N : 1 `Country`) - participação parcial em ambos.
- `resides_in_state` (`Billionaire` N : 1 `State`) - participação parcial em ambos.
- `belongs_to_country` (`State` N : 1 `Country`) - participação total em `State`, parcial em `Country`.
- `belongs_to_industry` (`Billionaire` N : 1 `Industry`) - participação total em `Billionaire`, parcial em `Industry`.
- `affiliated_with` (`Billionaire` N : 1 `Organization`) - participação parcial em ambos.
- `has_wealth_source` (`Billionaire` M : N `WealthSource`) - participação total em `Billionaire`, parcial em `WealthSource`.

### Diagramas ER

Para facilitar a leitura, gerámos no `dbdia` (`docs/billionaires.er`) um diagrama com as entidades e respetivos atributos e outro apenas com os relacionamentos:

![Diagrama ER - Entidades e atributos](er_diagram.png)

![Diagrama ER - Relacionamentos](er_relationships.png)

## 1.2 Modelo relacional

A passagem para o esquema relacional (`docs/billionaires.sch`) seguiu as regras habituais de mapeamento:
1. Cada entidade-tipo deu origem a uma tabela com a respetiva chave primária (e `name` `UNIQUE NOT NULL` nas tabelas de catálogo).
2. Nos relacionamentos `1:N`, a chave primária do lado `1` passou como chave estrangeira para o lado `N` (`NOT NULL` quando a participação é total, `NULL` quando é parcial).
3. O relacionamento `M:N` (`has_wealth_source`) deu origem à tabela associativa `billionaire_sources(billionaire_id, source_id)`.

### Esquema relacional (7 tabelas)

- **`countries`** (<u>`country_id`</u>, `name`, `cpi`, `cpi_change`, `gdp_usd`, `tertiary_education_pct`, `primary_education_pct`, `life_expectancy`, `tax_revenue_pct`, `total_tax_rate_pct`, `population`, `latitude`, `longitude`)
- **`states`** (<u>`state_id`</u>, `name`, `region`, `country_id`)
  - `country_id` -> `countries(country_id)`
- **`industries`** (<u>`industry_id`</u>, `name`)
- **`organizations`** (<u>`organization_id`</u>, `name`)
- **`wealth_sources`** (<u>`source_id`</u>, `name`)
- **`billionaires`** (<u>`billionaire_id`</u>, `rank`, `net_worth_million`, `full_name`, `first_name`, `last_name`, `age`, `birth_date`, `gender`, `self_made`, `status`, `title`, `residence_city`, `citizenship_country_id`, `residence_country_id`, `residence_state_id`, `industry_id`, `organization_id`)
  - `citizenship_country_id` -> `countries(country_id)`
  - `residence_country_id` -> `countries(country_id)`
  - `residence_state_id` -> `states(state_id)`
  - `industry_id` -> `industries(industry_id)`
  - `organization_id` -> `organizations(organization_id)`
- **`billionaire_sources`** (<u>`billionaire_id`</u>, <u>`source_id`</u>)
  - `billionaire_id` -> `billionaires(billionaire_id)`
  - `source_id` -> `wealth_sources(source_id)`

![Diagrama do modelo relacional em 3FN](relational_diagram.png)

### Normalização (3FN)

- **1FN:** todas as colunas têm valores atómicos. Os múltiplos valores separados por vírgula em `source` foram separados em `wealth_sources` e `billionaire_sources`.
- **2FN:** seis tabelas têm chave primária simples e a única com chave composta (`billionaire_sources`) não tem atributos não-chave, pelo que não há dependências parciais.
- **3FN:** não existem dependências transitivas:
  - Os 11 indicadores económicos/geográficos ficaram em `countries` (em vez de se repetirem por bilionário).
  - A região dos estados ficou em `states` (evitando repetir e inconsistências como um registo da Califórnia marcado como `South` em vez de `West`).
  - `organizations` não foi ligada a `industries` nem a `countries`, pois o dataset não traz país-sede e há organizações com bilionários de setores diferentes (ex.: *Sequoia*).
  - Em `billionaires`, `rank` representa o ranking oficial da Forbes de 2023 e `residence_country_id` mantém-se a par de `residence_state_id` porque só residentes nos EUA têm estado preenchido.
