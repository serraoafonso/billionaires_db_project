-- 10 interrogacoes do projeto (as mesmas que estao no app.py)

-- Q1: top 10 mais ricos (LEFT JOIN porque a organizacao pode ser NULL)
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

-- Q2: riqueza por pais de cidadania, so paises com 10 ou mais bilionarios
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

-- Q3: por industria, idade media e % de self-made (self_made e 0/1, o SUM conta os self-made)
SELECT i.industry_id,
       i.name AS industry,
       COUNT(*) AS num_billionaires,
       ROUND(AVG(b.age), 1) AS avg_age,
       ROUND(100.0 * SUM(b.self_made) / COUNT(*), 1) AS self_made_pct
FROM industries i
JOIN billionaires b ON b.industry_id = i.industry_id
GROUP BY i.industry_id, i.name
ORDER BY self_made_pct DESC;

-- Q4: bilionarios com 3 ou mais fontes de riqueza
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

-- Q5: bilionarios que vivem fora do pais de cidadania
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

-- Q6: o mais rico de cada pais (se houver empate aparecem os dois)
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

-- Q7: self-made com pelo menos 10x a media da sua industria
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

-- Q8: bilionarios e riqueza total por estado dos EUA
SELECT s.state_id,
       s.name AS state,
       s.region,
       COUNT(b.billionaire_id) AS num_billionaires,
       COALESCE(SUM(b.net_worth_million), 0) AS total_net_worth_million
FROM states s
LEFT JOIN billionaires b ON b.residence_state_id = s.state_id
GROUP BY s.state_id, s.name, s.region
ORDER BY num_billionaires DESC, s.name;

-- Q9: paises onde nenhum bilionario e self-made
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

-- Q10: bilionarios por milhao de habitantes e nivel do PIB per capita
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
