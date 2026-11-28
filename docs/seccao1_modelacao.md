# 1. Modelação da Base de Dados

## 1.1 Descrição do universo e modelo ER

### Requisitos do universo

O projeto utiliza o conjunto de dados *Billionaires Statistics Dataset*, referente à lista de bilionários da Forbes de 2023. A partir da análise do ficheiro original (`Billionaires.tsv`), definiram-se os seguintes requisitos para a base de dados:

- Cada bilionário (ou núcleo familiar listado em conjunto, como *Bernard Arnault & family*) é identificado por um código único (`billionaire_id`). Não é possível usar o nome nem o lugar no ranking como chave primária, pois existem pessoas diferentes com o mesmo nome no dataset (por exemplo, *Li Li* e *Wang Yanqing & family*) e há vários empates na coluna `rank`.
- Para cada bilionário pretende-se guardar: posição no ranking (`rank`), património líquido em milhões de dólares (`net_worth_million`), nome completo (`full_name`), primeiro nome (`first_name`, opcional em casos como *Jay-Z* ou *Rihanna*), apelido (`last_name`), idade (`age`, opcional), data de nascimento (`birth_date`, opcional), género (`gender`), indicação de fortuna construída pelo próprio (`self_made`), estado de variação da fortuna (`status`, que assume os valores `U`, `D`, `E`, `N`, `R` ou `Split Family Fortune`), cargo ou título (`title`, opcional) e cidade de residência (`residence_city`, opcional).
- Cada país ou território (`Country`) é identificado por `country_id` e tem um nome único (`name`). Quando disponíveis, guardam-se os respetivos indicadores demográficos, económicos e geográficos: índice de preços no consumidor (`cpi`), variação do CPI (`cpi_change`), PIB em dólares (`gdp_usd`), taxas brutas de matrícula no ensino superior (`tertiary_education_pct`) e primário (`primary_education_pct`), esperança média de vida (`life_expectancy`), receita fiscal em percentagem do PIB (`tax_revenue_pct`), taxa tributária total (`total_tax_rate_pct`), população (`population`), latitude (`latitude`) e longitude (`longitude`).
- Todos os bilionários têm exatamente um país de cidadania (`has_citizenship`), mas o país de residência (`resides_in_country`) é opcional, dado que alguns registos não têm essa informação preenchida. Um país pode aparecer associado a zero ou vários bilionários em qualquer um destes papéis.
- Para os bilionários que residem nos Estados Unidos, o dataset indica também o estado de residência (`State`) e a respetiva região censitária (`region`: `West`, `South`, `Northeast`, `Midwest` ou `U.S. Territories`). Cada estado tem um nome único, pertence obrigatoriamente a um país (`belongs_to_country`) e pode acolher vários bilionários (`resides_in_state`, opcional do lado do bilionário).
- Cada setor económico (`Industry`) tem um identificador e um nome único (`name`). Todo o bilionário pertence obrigatoriamente a exatamente um setor económico (`belongs_to_industry`).
- Cada organização ou fundação (`Organization`) tem um identificador e um nome único (`name`). Um bilionário pode estar ligado a no máximo uma organização (`affiliated_with`), sendo esta associação opcional. O atributo `title` foi mantido na entidade `Billionaire` porque existem vários bilionários com título (como *Philanthropist* ou *Investor*) sem organização associada.
- Cada bilionário tem uma ou mais fontes de riqueza (`WealthSource`), dado que na coluna original `source` aparecem frequentemente várias fontes separadas por vírgula (por exemplo, `"Tesla, SpaceX"`). Como uma mesma fonte de riqueza pode estar ligada a vários bilionários, o relacionamento `has_wealth_source` é muitos-para-muitos (`M:N`).

### Notas sobre atributos removidos e mantidos

Na passagem dos dados originais para o modelo ER, algumas colunas foram descartadas para evitar redundância:

- `category`: tem exatamente os mesmos valores que `industries` em todas as linhas do ficheiro.
- `birthYear`, `birthMonth` e `birthDay`: são diretamente obtíveis a partir de `birth_date`.
- `date`: corresponde apenas à data e hora de recolha do ficheiro (4 de abril de 2023), sem relevância para o domínio.

Por outro lado, manteve-se o atributo `age` a par de `birth_date`, porque existem bilionários no dataset com idade preenchida mas sem data de nascimento. Optou-se também por manter `residence_city` como atributo simples de `Billionaire`, visto que a cidade não tem atributos próprios no ficheiro e vários registos indicam o país ou estado sem indicar a cidade.

### Resumo das entidades-tipo e relacionamentos

**Entidades-tipo:**
- `Billionaire` (`billionaire_id`, `rank`, `net_worth_million`, `full_name`, `first_name`, `last_name`, `age`, `birth_date`, `gender`, `self_made`, `status`, `title`, `residence_city`)
- `Country` (`country_id`, `name`, `cpi`, `cpi_change`, `gdp_usd`, `tertiary_education_pct`, `primary_education_pct`, `life_expectancy`, `tax_revenue_pct`, `total_tax_rate_pct`, `population`, `latitude`, `longitude`)
- `State` (`state_id`, `name`, `region`)
- `Industry` (`industry_id`, `name`)
- `Organization` (`organization_id`, `name`)
- `WealthSource` (`source_id`, `name`)

**Relacionamentos:**
- `has_citizenship` (`Billionaire` N : 1 `Country`) - participação total em `Billionaire`, parcial em `Country`.
- `resides_in_country` (`Billionaire` N : 1 `Country`) - participação parcial em ambos.
- `resides_in_state` (`Billionaire` N : 1 `State`) - participação parcial em ambos.
- `belongs_to_country` (`State` N : 1 `Country`) - participação total em `State`, parcial em `Country`.
- `belongs_to_industry` (`Billionaire` N : 1 `Industry`) - participação total em `Billionaire`, parcial em `Industry`.
- `affiliated_with` (`Billionaire` N : 1 `Organization`) - participação parcial em ambos.
- `has_wealth_source` (`Billionaire` M : N `WealthSource`) - participação total em `Billionaire`, parcial em `WealthSource`.

### Diagramas do modelo ER

Para facilitar a leitura, apresentam-se o diagrama ER completo (com entidades, atributos e relacionamentos) e uma vista simplificada apenas com as entidades e relacionamentos.

![Diagrama ER completo](er_diagram.png)

![Diagrama ER simplificado (entidades e relacionamentos)](er_relationships.png)

---

## 1.2 Modelo relacional

### Mapeamento do modelo ER para o modelo relacional

O mapeamento do modelo ER para o esquema relacional seguiu as regras habituais:

1. Cada uma das 6 entidades-tipo deu origem a uma tabela (`billionaires`, `countries`, `states`, `industries`, `organizations` e `wealth_sources`) com a respetiva chave primária. Os nomes naturais das tabelas de catálogo (`name`) têm restrição `UNIQUE NOT NULL`.
2. Cada relacionamento `1:N` foi traduzido pela inclusão da chave primária do lado `1` como chave externa na tabela do lado `N`, com `NOT NULL` nos casos de participação total e permitindo `NULL` nos casos de participação parcial:
   - `citizenship_country_id` (`NOT NULL`), `residence_country_id` (`NULL`), `residence_state_id` (`NULL`), `industry_id` (`NOT NULL`) e `organization_id` (`NULL`) em `billionaires`;
   - `country_id` (`NOT NULL`) em `states`.
3. O relacionamento `M:N` `has_wealth_source` deu origem à tabela associativa `billionaire_sources`, com chave primária composta `(billionaire_id, source_id)` e chaves externas para `billionaires` e `wealth_sources`.

### Esquema relacional

As chaves primárias encontram-se sublinhadas e as chaves externas estão indicadas de seguida:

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

### Verificação da 3.ª Forma Normal (3FN)

- **1.ª Forma Normal (1FN):** todos os atributos guardam valores atómicos. A coluna `source` do ficheiro original continha listas de várias fontes separadas por vírgula e foi separada em `wealth_sources` e `billionaire_sources`.
- **2.ª Forma Normal (2FN):** todas as tabelas de entidades têm chave primária simples, pelo que não podem existir dependências parciais. A única tabela com chave composta é `billionaire_sources(billionaire_id, source_id)`, que não possui atributos não-chave.
- **3.ª Forma Normal (3FN):** não existem dependências transitivas entre atributos não-chave em nenhuma das tabelas:
  - Em `countries`, todos os indicadores dependem diretamente do país (`country_id`), eliminando a dependência transitiva `billionaire_id -> country -> indicadores` que existia no ficheiro original.
  - Em `states`, `region` e `country_id` dependem diretamente do estado (`state_id`), eliminando a dependência transitiva `billionaire_id -> state -> residenceStateRegion` e evitando inconsistências nos nomes de regiões.
  - Em `industries`, `organizations` e `wealth_sources`, cada tabela contém apenas o identificador e o nome único. Não se associou país ou indústria a `organizations` porque o ficheiro original não inclui sede da organização e há organizações ligadas a bilionários de setores diferentes (por exemplo, *Sequoia*).
  - Em `billionaires`, todos os atributos descrevem diretamente o bilionário. Relativamente a `rank`, embora num único ranking anual esteja ordenado por `net_worth_million`, representa a posição relativa no conjunto global da lista e não uma propriedade intrínseca do valor da fortuna. Quanto a `residence_country_id` e `residence_state_id`, o estado existe apenas para residentes nos Estados Unidos, pelo que `residence_country_id` continua a ser necessário para todos os restantes bilionários que residem noutros países.
