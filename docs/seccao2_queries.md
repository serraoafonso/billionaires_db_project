# 2.2 Interrogações SQL

As 10 interrogações estão em `sql/queries.sql` e foram testadas sobre `billionaires.db`. Estão ordenadas por complexidade crescente: começam com junções e agregações simples e terminam com subqueries correlacionadas, `EXISTS`/`NOT EXISTS` e CTEs. Todas devolvem as chaves primárias das entidades (`billionaire_id`, `country_id`, `industry_id`, `state_id`, ...) para que a aplicação Flask possa gerar links para `/T/k`.

| # | Interrogação | Técnicas | Linhas |
| --- | --- | --- | ---: |
| Q1 | Top 10 bilionários mais ricos | `JOIN` múltiplos, `LEFT JOIN`, `ORDER BY`, `LIMIT` | 10 |
| Q2 | Riqueza por país de cidadania | `GROUP BY`, `HAVING`, `COUNT`, `SUM`, `AVG` | 30 |
| Q3 | Indústrias e percentagem de self-made | agregação com expressões, `ROUND` | 18 |
| Q4 | Bilionários com 3 ou mais fontes de riqueza | tabela associativa M:N, `HAVING`, `GROUP_CONCAT` | 20 |
| Q5 | Bilionários que vivem fora do país de cidadania | duas junções à mesma tabela (aliases) | 278 |
| Q6 | Bilionário mais rico de cada país | subquery correlacionada com `MAX`, empates | 83 |
| Q7 | Self-made muito acima da média da sua indústria | subquery correlacionada com `AVG` | 13 |
| Q8 | Bilionários por estado dos EUA | `LEFT JOIN`, `COALESCE` | 45 |
| Q9 | Países sem nenhum bilionário self-made | `EXISTS` / `NOT EXISTS` | 8 |
| Q10 | Bilionários por milhão de habitantes | `WITH` (CTE), `CASE`, cálculos com indicadores | 61 |

### Q1: Top 10 bilionários mais ricos

Os 10 bilionários com maior fortuna, com país de cidadania, indústria e organização (LEFT JOIN porque a organização é opcional).

```sql
SELECT b.billionaire_id,
       b.full_name,
       b.net_worth_million,
       c.country_id,
       c.name AS citizenship_country,
       i.industry_id,
       i.name AS industry,
       o.organization_id,
       o.name AS organization
FROM billionaires b
JOIN countries c ON c.country_id = b.citizenship_country_id
JOIN industries i ON i.industry_id = b.industry_id
LEFT JOIN organizations o ON o.organization_id = b.organization_id
ORDER BY b.net_worth_million DESC
LIMIT 10;
```

**Resultado:** 10 linhas (primeiras 5):

| billionaire_id | full_name | net_worth_million | country_id | citizenship_country | industry_id | industry | organization_id | organization |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Bernard Arnault & family | 211000 | 30 | France | 5 | Fashion & Retail | 153 | LVMH Moët Hennessy Louis Vuitton |
| 2 | Elon Musk | 180000 | 84 | United States | 1 | Automotive | 259 | Tesla |
| 3 | Jeff Bezos | 114000 | 84 | United States | 17 | Technology | 8 | Amazon |
| 4 | Larry Ellison | 107000 | 84 | United States | 17 | Technology | 192 | Oracle |
| 5 | Warren Buffett | 106000 | 84 | United States | 6 | Finance & Investments | 30 | Berkshire Hathaway Inc. (Cl A) |

**Análise:** Os três mais ricos são Bernard Arnault (LVMH, 211 000 M$), Elon Musk (Tesla, 180 000 M$) e Jeff Bezos (Amazon, 114 000 M$). Dos 10, 7 têm cidadania dos Estados Unidos e 4 pertencem à indústria *Technology*.

### Q2: Riqueza por país de cidadania

Número de bilionários, riqueza total e média por país, só para países com pelo menos 10 bilionários (GROUP BY + HAVING).

```sql
SELECT c.country_id,
       c.name AS country,
       COUNT(*) AS num_billionaires,
       SUM(b.net_worth_million) AS total_net_worth_million,
       ROUND(AVG(b.net_worth_million), 1) AS avg_net_worth_million
FROM billionaires b
JOIN countries c ON c.country_id = b.citizenship_country_id
GROUP BY c.country_id, c.name
HAVING COUNT(*) >= 10
ORDER BY total_net_worth_million DESC;
```

**Resultado:** 30 linhas (primeiras 5):

| country_id | country | num_billionaires | total_net_worth_million | avg_net_worth_million |
| --- | --- | --- | --- | --- |
| 84 | United States | 735 | 4490800 | 6109.9 |
| 21 | China | 491 | 1648300 | 3357.0 |
| 38 | India | 169 | 674800 | 3992.9 |
| 30 | France | 43 | 590000 | 13720.9 |
| 32 | Germany | 126 | 585400 | 4646.0 |

**Análise:** 30 países têm pelo menos 10 bilionários. Os Estados Unidos dominam (735 bilionários e cerca de 4,5 biliões de dólares), seguidos da China (491) e da Índia (169). A França tem só 43 bilionários mas a maior média (13 721 M$), muito influenciada por Bernard Arnault.

### Q3: Indústrias e percentagem de self-made

Para cada indústria: número de bilionários, idade média e percentagem de self-made (self_made vale 0/1, por isso SUM conta os self-made).

```sql
SELECT i.industry_id,
       i.name AS industry,
       COUNT(*) AS num_billionaires,
       ROUND(AVG(b.age), 1) AS avg_age,
       ROUND(100.0 * SUM(b.self_made) / COUNT(*), 1) AS self_made_pct
FROM industries i
JOIN billionaires b ON b.industry_id = i.industry_id
GROUP BY i.industry_id, i.name
ORDER BY self_made_pct DESC;
```

**Resultado:** 18 linhas (primeiras 5):

| industry_id | industry | num_billionaires | avg_age | self_made_pct |
| --- | --- | --- | --- | --- |
| 17 | Technology | 314 | 57.3 | 93.0 |
| 18 | Telecom | 31 | 66.7 | 83.9 |
| 8 | Gambling & Casinos | 25 | 68.5 | 76.0 |
| 6 | Finance & Investments | 372 | 65.5 | 74.2 |
| 4 | Energy | 100 | 67.8 | 73.0 |

**Análise:** A *Technology* é a indústria com mais self-made (93%) e também a de idade média mais baixa (57,3 anos). No extremo oposto estão *Diversified* (44,4%), *Construction & Engineering* e *Food & Beverage* (cerca de 51%), setores com mais fortunas herdadas. No total, 68,6% dos bilionários são self-made.

### Q4: Bilionários com 3 ou mais fontes de riqueza

Usa a tabela associativa billionaire_sources (M:N) para contar e listar as fontes de cada bilionário (GROUP BY + HAVING + GROUP_CONCAT).

```sql
SELECT b.billionaire_id,
       b.full_name,
       b.net_worth_million,
       COUNT(bs.source_id) AS num_sources,
       GROUP_CONCAT(ws.name, ', ') AS sources
FROM billionaires b
JOIN billionaire_sources bs ON bs.billionaire_id = b.billionaire_id
JOIN wealth_sources ws ON ws.source_id = bs.source_id
GROUP BY b.billionaire_id, b.full_name, b.net_worth_million
HAVING COUNT(bs.source_id) >= 3
ORDER BY num_sources DESC, b.net_worth_million DESC;
```

**Resultado:** 20 linhas (primeiras 5):

| billionaire_id | full_name | net_worth_million | num_sources | sources |
| --- | --- | --- | --- | --- |
| 122 | Alisher Usmanov | 14400 | 3 | investments, steel, telecom |
| 140 | Mikhail Fridman | 12600 | 3 | banking, oil, telecom |
| 146 | Robert Kuok | 11800 | 3 | palm oil, property, shipping |
| 161 | Philip Anschutz | 10900 | 3 | energy, entertainment, sports |
| 250 | German Khan | 8200 | 3 | banking, oil, telecom |

**Análise:** 20 bilionários têm 3 fontes de riqueza, que é o máximo no dataset (ex.: Alisher Usmanov com *investments, steel, telecom*). Esta query só é possível porque a coluna `source` foi separada em `wealth_sources` e `billionaire_sources`.

### Q5: Bilionários que vivem fora do país de cidadania

Junta countries duas vezes (aliases cit e res) para comparar país de cidadania e país de residência.

```sql
SELECT b.billionaire_id,
       b.full_name,
       b.net_worth_million,
       cit.country_id AS citizenship_country_id,
       cit.name AS citizenship_country,
       res.country_id AS residence_country_id,
       res.name AS residence_country
FROM billionaires b
JOIN countries cit ON cit.country_id = b.citizenship_country_id
JOIN countries res ON res.country_id = b.residence_country_id
WHERE b.residence_country_id <> b.citizenship_country_id
ORDER BY b.net_worth_million DESC;
```

**Resultado:** 278 linhas (primeiras 5):

| billionaire_id | full_name | net_worth_million | citizenship_country_id | citizenship_country | residence_country_id | residence_country |
| --- | --- | --- | --- | --- | --- | --- |
| 29 | Klaus-Michael Kuehne | 39100 | 32 | Germany | 75 | Switzerland |
| 30 | Giovanni Ferrero | 38900 | 42 | Italy | 11 | Belgium |
| 38 | Robin Zeng | 33400 | 35 | Hong Kong | 21 | China |
| 40 | Len Blavatnik | 32100 | 84 | United States | 83 | United Kingdom |
| 41 | Alain Wertheimer | 31600 | 30 | France | 84 | United States |

**Análise:** 278 bilionários vivem fora do país de cidadania. Os destinos mais comuns são o Reino Unido (47), os Estados Unidos e a Suíça (41 cada) e a China (40). Os 38 bilionários sem país de residência ficam de fora por causa do `JOIN`.

### Q6: Bilionário mais rico de cada país

Subquery correlacionada: para cada bilionário calcula o máximo do seu país e mantém só quem tem esse valor. Em caso de empate no topo aparecem todos os empatados (não usamos LIMIT 1).

```sql
SELECT c.country_id,
       c.name AS country,
       b.billionaire_id,
       b.full_name,
       b.net_worth_million
FROM billionaires b
JOIN countries c ON c.country_id = b.citizenship_country_id
WHERE b.net_worth_million = (
        SELECT MAX(b2.net_worth_million)
        FROM billionaires b2
        WHERE b2.citizenship_country_id = b.citizenship_country_id
      )
ORDER BY b.net_worth_million DESC;
```

**Resultado:** 83 linhas (primeiras 5):

| country_id | country | billionaire_id | full_name | net_worth_million |
| --- | --- | --- | --- | --- |
| 30 | France | 1 | Bernard Arnault & family | 211000 |
| 84 | United States | 2 | Elon Musk | 180000 |
| 51 | Mexico | 8 | Carlos Slim Helu & family | 93000 |
| 38 | India | 9 | Mukesh Ambani | 83400 |
| 72 | Spain | 13 | Amancio Ortega | 77300 |

**Análise:** Há 77 países com bilionários, mas a query devolve 83 linhas: em 5 países (Bulgária, Líbano, Peru, Suíça e Taiwan) há empate no topo e todos os empatados aparecem (no Peru são 3). Com `ORDER BY ... LIMIT 1` perdia-se essa informação.

### Q7: Self-made muito acima da média da sua indústria

Bilionários self-made com fortuna pelo menos 10 vezes superior à média da sua indústria (subquery correlacionada com AVG).

```sql
SELECT b.billionaire_id,
       b.full_name,
       b.net_worth_million,
       i.industry_id,
       i.name AS industry,
       ROUND((SELECT AVG(b2.net_worth_million)
              FROM billionaires b2
              WHERE b2.industry_id = b.industry_id), 1) AS industry_avg_million
FROM billionaires b
JOIN industries i ON i.industry_id = b.industry_id
WHERE b.self_made = 1
  AND b.net_worth_million >= 10 * (
        SELECT AVG(b2.net_worth_million)
        FROM billionaires b2
        WHERE b2.industry_id = b.industry_id
      )
ORDER BY b.net_worth_million DESC;
```

**Resultado:** 13 linhas (primeiras 5):

| billionaire_id | full_name | net_worth_million | industry_id | industry | industry_avg_million |
| --- | --- | --- | --- | --- | --- |
| 2 | Elon Musk | 180000 | 1 | Automotive | 7195.9 |
| 3 | Jeff Bezos | 114000 | 17 | Technology | 5980.6 |
| 4 | Larry Ellison | 107000 | 17 | Technology | 5980.6 |
| 5 | Warren Buffett | 106000 | 6 | Finance & Investments | 4314.8 |
| 6 | Bill Gates | 104000 | 17 | Technology | 5980.6 |

**Análise:** 13 bilionários self-made têm pelo menos 10 vezes a média da sua indústria. 10 dos 13 são dos EUA e 7 são da *Technology* (Bezos, Ellison, Gates, Ballmer, Page, Brin, Zuckerberg), além de Musk, Buffett, Bloomberg, Carlos Slim, Amancio Ortega e Zhong Shanshan.

### Q8: Bilionários por estado dos EUA

Número de bilionários residentes e riqueza total por estado, com a região (LEFT JOIN a partir de states + COALESCE).

```sql
SELECT s.state_id,
       s.name AS state,
       s.region,
       COUNT(b.billionaire_id) AS num_billionaires,
       COALESCE(SUM(b.net_worth_million), 0) AS total_net_worth_million
FROM states s
LEFT JOIN billionaires b ON b.residence_state_id = s.state_id
GROUP BY s.state_id, s.name, s.region
ORDER BY num_billionaires DESC, s.name;
```

**Resultado:** 45 linhas (primeiras 5):

| state_id | state | region | num_billionaires | total_net_worth_million |
| --- | --- | --- | --- | --- |
| 4 | California | West | 178 | 882800 |
| 29 | New York | Northeast | 128 | 731800 |
| 7 | Florida | South | 94 | 382200 |
| 39 | Texas | South | 70 | 576500 |
| 11 | Illinois | Midwest | 24 | 102500 |

**Análise:** A Califórnia (178), Nova Iorque (128), a Florida (94) e o Texas (70) concentram a maioria dos bilionários residentes nos EUA. Por região, o *West* lidera (257), seguido do *South* (235). Como todos os 45 estados da tabela vêm do dataset, nenhum aparece com 0, mas o `LEFT JOIN` garante que apareceriam caso existissem.

### Q9: Países sem nenhum bilionário self-made

Países com bilionários em que toda a riqueza é herdada (EXISTS + NOT EXISTS).

```sql
SELECT c.country_id,
       c.name AS country,
       (SELECT COUNT(*)
        FROM billionaires b
        WHERE b.citizenship_country_id = c.country_id) AS num_billionaires
FROM countries c
WHERE EXISTS (
        SELECT 1 FROM billionaires b
        WHERE b.citizenship_country_id = c.country_id
      )
  AND NOT EXISTS (
        SELECT 1 FROM billionaires b
        WHERE b.citizenship_country_id = c.country_id
          AND b.self_made = 1
      )
ORDER BY num_billionaires DESC, c.name;
```

**Resultado:** 8 linhas (primeiras 5):

| country_id | country | num_billionaires |
| --- | --- | --- |
| 61 | Peru | 4 |
| 53 | Morocco | 2 |
| 12 | Belize | 1 |
| 47 | Liechtenstein | 1 |
| 54 | Nepal | 1 |

**Análise:** 8 países têm bilionários mas nenhum self-made. O Peru é o caso mais expressivo (4 bilionários, todos com fortuna herdada); os restantes, incluindo Portugal, têm apenas 1 ou 2 bilionários.

### Q10: Bilionários por milhão de habitantes

Densidade de bilionários por país usando a população, com PIB per capita e classificação Alto/Médio/Baixo (WITH + CASE).

```sql
WITH country_stats AS (
    SELECT citizenship_country_id AS country_id,
           COUNT(*) AS num_billionaires
    FROM billionaires
    GROUP BY citizenship_country_id
)
SELECT c.country_id,
       c.name AS country,
       cs.num_billionaires,
       c.population,
       ROUND(cs.num_billionaires * 1000000.0 / c.population, 3) AS billionaires_per_million,
       ROUND(1.0 * c.gdp_usd / c.population, 0) AS gdp_per_capita_usd,
       CASE
           WHEN 1.0 * c.gdp_usd / c.population >= 40000 THEN 'Alto'
           WHEN 1.0 * c.gdp_usd / c.population >= 10000 THEN 'Médio'
           ELSE 'Baixo'
       END AS gdp_per_capita_level
FROM country_stats cs
JOIN countries c ON c.country_id = cs.country_id
WHERE c.population IS NOT NULL
  AND c.gdp_usd IS NOT NULL
ORDER BY billionaires_per_million DESC;
```

**Resultado:** 61 linhas (primeiras 5):

| country_id | country | num_billionaires | population | billionaires_per_million | gdp_per_capita_usd | gdp_per_capita_level |
| --- | --- | --- | --- | --- | --- | --- |
| 52 | Monaco | 3 | 38964 | 76.994 | 184397.0 | Alto |
| 47 | Liechtenstein | 1 | 38019 | 26.303 | 172357.0 | Alto |
| 23 | Cyprus | 9 | 1198575 | 7.509 | 20495.0 | Médio |
| 68 | Singapore | 37 | 5703569 | 6.487 | 65233.0 | Alto |
| 75 | Switzerland | 41 | 8574832 | 4.781 | 81994.0 | Alto |

**Análise:** Considerando a população, os pequenos países ricos destacam-se: Mónaco (77 bilionários por milhão de habitantes), Liechtenstein, Chipre, Singapura e Suíça. Os EUA têm 2,2 por milhão, a China 0,35, a Índia 0,12 e Portugal 0,10. Quase todos os países do topo têm PIB per capita *Alto*.
