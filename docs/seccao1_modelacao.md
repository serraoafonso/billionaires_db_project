# 1. Modelação da Base de Dados

## 1.1 Descrição do universo e modelo ER

### Análise do dataset e requisitos

O trabalho tem por base o *Billionaires Statistics Dataset* (`data/Billionaires.tsv`), que reúne informação sobre os bilionários da lista da Forbes de 2023 (2.640 entradas e 35 colunas no ficheiro original). Depois de analisar os dados e verificar valores em falta, repetições e relações entre colunas, chegámos aos seguintes requisitos para a base de dados:

- **Bilionários (`Billionaire`):** cada registo corresponde a um bilionário (ou família listada em conjunto, como *Bernard Arnault & family*). Como existem pessoas diferentes com exatamente o mesmo nome no ficheiro (por exemplo, dois registos distintos para *Li Li* e dois para *Wang Yanqing & family*, com idades, datas de nascimento e cidades diferentes) e há vários empates na posição do ranking (`rank`), optámos por identificar cada bilionário com um identificador numérico próprio (`billionaire_id`). Guardam-se ainda o `rank`, o património líquido em milhões de USD (`net_worth_million`), o nome completo (`full_name`), primeiro nome (`first_name`, opcional em nomes artísticos como *Jay-Z* ou *Rihanna*), apelido (`last_name`), idade (`age`, opcional), data de nascimento (`birth_date`, opcional), género (`gender`), se a fortuna foi construída pelo próprio (`self_made`), o estado de evolução da fortuna (`status`, que assume `U`, `D`, `E`, `N`, `R` ou `Split Family Fortune`), o cargo ou título (`title`, opcional) e a cidade de residência (`residence_city`, opcional).
- **Países (`Country`):** cada país ou território tem um identificador (`country_id`) e um nome único (`name`). Para os países onde há informação disponível no dataset, guardam-se os 11 indicadores socioeconómicos e geográficos: `cpi`, `cpi_change`, `gdp_usd`, `tertiary_education_pct`, `primary_education_pct`, `life_expectancy`, `tax_revenue_pct`, `total_tax_rate_pct`, `population`, `latitude` e `longitude`. Todos estes indicadores são opcionais, já que alguns países só aparecem na cidadania ou não têm todos os dados preenchidos. Um bilionário tem obrigatoriamente um país de cidadania (`has_citizenship`), enquanto o país de residência (`resides_in_country`) é opcional, porque existem registos sem essa informação.
- **Estados (`State`):** para os bilionários residentes nos Estados Unidos, o ficheiro indica também o estado e a respetiva região censitária (`West`, `South`, `Northeast`, `Midwest` ou `U.S. Territories`). Cada estado tem identificador (`state_id`), nome único (`name`), região (`region`) e pertence obrigatoriamente a um país (`belongs_to_country`). Um bilionário pode residir num estado (`resides_in_state`), sendo esta ligação opcional.
- **Setores económicos (`Industry`):** cada setor tem identificador (`industry_id`) e nome único (`name`). Todos os bilionários pertencem obrigatoriamente a um setor (`belongs_to_industry`).
- **Organizações (`Organization`):** algumas entradas indicam uma empresa ou fundação associada (ex.: *Meta Platforms*, *Oracle*, *Bill & Melinda Gates Foundation*), modelada com `organization_id` e `name` único. A ligação `affiliated_with` é opcional do lado do bilionário, porque a maioria dos registos não tem organização preenchida. O atributo `title` foi mantido em `Billionaire` e não na ligação com `Organization`, pois vários bilionários têm título (como *Philanthropist* ou *Investor*) sem organização associada.
- **Fontes de riqueza (`WealthSource`):** na coluna original `source`, muitos bilionários têm várias fontes na mesma célula separadas por vírgula (por exemplo, `"Tesla, SpaceX"` ou `"Banking, insurance, media"`). Para evitar guardar listas de valores num só campo, separámos as fontes numa entidade própria (`source_id`, `name`). Cada bilionário tem obrigatoriamente pelo menos uma fonte de riqueza e a mesma fonte pode estar associada a vários bilionários (`has_wealth_source`, relação `M:N`).

### Decisões sobre atributos descartados e mantidos

Ao passar do ficheiro tabular para o modelo ER, removemos cinco colunas que não acrescentavam informação nova:

- `category`: verificámos que tem exatamente os mesmos valores que `industries` em todas as linhas do ficheiro.
- `birthYear`, `birthMonth` e `birthDay`: são redundantes porque se obtêm diretamente a partir de `birth_date`.
- `date`: corresponde apenas à data e hora de recolha do ficheiro (4 de abril de 2023), não sendo um atributo do domínio.

Por outro lado, decidimos manter `age` mesmo tendo `birth_date`, porque existem bilionários no ficheiro com a idade preenchida mas sem data de nascimento; apagá-la faria perder esses dados. Também deixámos `residence_city` como atributo simples de `Billionaire` em vez de criar uma tabela de cidades: a cidade não tem nenhum atributo próprio no dataset (nem população nem coordenadas) e há dezenas de registos com país ou estado preenchidos mas sem cidade.

### Entidades-tipo e relacionamentos

**Entidades-tipo (6):**
- `Billionaire`: `_billionaire_id_`, `rank`, `net_worth_million`, `full_name`, `first_name ?`, `last_name`, `age ?`, `birth_date ?`, `gender`, `self_made`, `status`, `title ?`, `residence_city ?`
- `Country`: `_country_id_`, `name`, `cpi ?`, `cpi_change ?`, `gdp_usd ?`, `tertiary_education_pct ?`, `primary_education_pct ?`, `life_expectancy ?`, `tax_revenue_pct ?`, `total_tax_rate_pct ?`, `population ?`, `latitude ?`, `longitude ?`
- `State`: `_state_id_`, `name`, `region`
- `Industry`: `_industry_id_`, `name`
- `Organization`: `_organization_id_`, `name`
- `WealthSource`: `_source_id_`, `name`

**Relacionamentos (7):**
- `has_citizenship` (`Billionaire` N : 1 `Country`): participação total em `Billionaire` (todos têm cidadania), parcial em `Country`.
- `resides_in_country` (`Billionaire` N : 1 `Country`): participação parcial em ambos.
- `resides_in_state` (`Billionaire` N : 1 `State`): participação parcial em ambos.
- `belongs_to_country` (`State` N : 1 `Country`): participação total em `State`, parcial em `Country`.
- `belongs_to_industry` (`Billionaire` N : 1 `Industry`): participação total em `Billionaire`, parcial em `Industry`.
- `affiliated_with` (`Billionaire` N : 1 `Organization`): participação parcial em ambos.
- `has_wealth_source` (`Billionaire` M : N `WealthSource`): participação total em `Billionaire`, parcial em `WealthSource`.

### Diagramas do modelo ER

Como `Billionaire` e `Country` têm muitos atributos, optámos por seguir a sugestão do enunciado e gerar no `dbdia` (a partir de `docs/billionaires.er`) dois diagramas separados para ficar mais legível: primeiro as entidades-tipo com todos os seus atributos e depois apenas os relacionamentos com cardinalidades e participações.

![Diagrama ER - Entidades-tipo e atributos](er_diagram.png)

![Diagrama ER - Relacionamentos](er_relationships.png)

---

## 1.2 Modelo relacional

### Mapeamento ER para o modelo relacional

A passagem do modelo ER para o esquema relacional (`docs/billionaires.sch`) foi feita aplicando diretamente as regras de mapeamento:

1. **Entidades-tipo:** cada uma das 6 entidades passou a uma tabela (`billionaires`, `countries`, `states`, `industries`, `organizations` e `wealth_sources`), mantendo a respetiva chave primária. Nas tabelas de catálogo, o atributo `name` tem restrição `UNIQUE NOT NULL` para impedir nomes repetidos.
2. **Relacionamentos `1:N`:** a chave primária do lado `1` passou como chave externa para a tabela do lado `N`. Nos casos de participação total a chave externa é `NOT NULL`, e nos de participação parcial aceita `NULL`:
   - em `billionaires`: `citizenship_country_id` (`NOT NULL`), `residence_country_id` (`NULL`), `residence_state_id` (`NULL`), `industry_id` (`NOT NULL`) e `organization_id` (`NULL`);
   - em `states`: `country_id` (`NOT NULL`).
3. **Relacionamento `M:N`:** `has_wealth_source` deu origem à tabela associativa `billionaire_sources`, cuja chave primária composta é `(billionaire_id, source_id)`, sendo ambas as colunas chaves externas.

### Esquema relacional (7 tabelas)

Chaves primárias sublinhadas e chaves externas indicadas abaixo de cada tabela:

- **`countries`** (<u>`country_id`</u>, `name` *(UNIQUE, NOT NULL)*, `cpi`, `cpi_change`, `gdp_usd`, `tertiary_education_pct`, `primary_education_pct`, `life_expectancy`, `tax_revenue_pct`, `total_tax_rate_pct`, `population`, `latitude`, `longitude`)
- **`states`** (<u>`state_id`</u>, `name` *(UNIQUE, NOT NULL)*, `region` *(NOT NULL)*, `country_id` *(NOT NULL)*)
  - `country_id` → `countries(country_id)`
- **`industries`** (<u>`industry_id`</u>, `name` *(UNIQUE, NOT NULL)*)
- **`organizations`** (<u>`organization_id`</u>, `name` *(UNIQUE, NOT NULL)*)
- **`wealth_sources`** (<u>`source_id`</u>, `name` *(UNIQUE, NOT NULL)*)
- **`billionaires`** (<u>`billionaire_id`</u>, `rank` *(NOT NULL)*, `net_worth_million` *(NOT NULL)*, `full_name` *(NOT NULL)*, `first_name`, `last_name` *(NOT NULL)*, `age`, `birth_date`, `gender` *(NOT NULL)*, `self_made` *(NOT NULL)*, `status` *(NOT NULL)*, `title`, `residence_city`, `citizenship_country_id` *(NOT NULL)*, `residence_country_id`, `residence_state_id`, `industry_id` *(NOT NULL)*, `organization_id`)
  - `citizenship_country_id` → `countries(country_id)`
  - `residence_country_id` → `countries(country_id)`
  - `residence_state_id` → `states(state_id)`
  - `industry_id` → `industries(industry_id)`
  - `organization_id` → `organizations(organization_id)`
- **`billionaire_sources`** (<u>`billionaire_id`</u>, <u>`source_id`</u>)
  - `billionaire_id` → `billionaires(billionaire_id)`
  - `source_id` → `wealth_sources(source_id)`

### Diagrama do modelo relacional

![Diagrama do modelo relacional em 3FN](relational_diagram.png)

### Justificação da 3.ª Forma Normal (3FN)

- **1.ª Forma Normal (1FN):** todas as colunas guardam apenas valores atómicos. O principal problema de 1FN do ficheiro original estava na coluna `source` (várias fontes separadas por vírgula na mesma célula), que foi resolvido com as tabelas `wealth_sources` e `billionaire_sources`.
- **2.ª Forma Normal (2FN):** seis das sete tabelas têm chave primária simples (uma só coluna), pelo que não há dependências parciais. A única tabela com chave composta é `billionaire_sources(billionaire_id, source_id)`, que não tem atributos não-chave.
- **3.ª Forma Normal (3FN):** não existem dependências transitivas entre atributos não-chave em nenhuma tabela:
  - Separar **`countries`** eliminou a repetição dos 11 indicadores macroeconómicos e geográficos que dependiam do país de residência (`billionaire_id -> country -> indicadores`).
  - Separar **`states`** eliminou a dependência transitiva `billionaire_id -> state -> residenceStateRegion` nos bilionários dos EUA e evita inconsistências nas regiões (no ficheiro original havia até um registo da Califórnia mal etiquetado como `South` em vez de `West`).
  - Em **`industries`**, **`organizations`** e **`wealth_sources`** existem apenas o identificador e o nome único. Não ligámos `organizations` a `countries` nem a `industries` porque o dataset não indica o país-sede da organização e existem organizações associadas a bilionários de setores diferentes (por exemplo, *Sequoia* surge tanto em *Finance & Investments* como em *Technology*).
  - Em **`billionaires`**, todos os campos dizem respeito diretamente ao bilionário. Duas notas finais sobre esta tabela: primeiro, `rank` é mantido por fazer parte do ranking oficial da Forbes de 2023 (a posição depende da ordenação global de todos os bilionários e não apenas do valor isolado da fortuna); segundo, `residence_country_id` continua a ser necessário a par de `residence_state_id` porque só os bilionários residentes nos EUA têm estado preenchido, ficando os restantes residentes noutros países com `residence_state_id` a `NULL`.
