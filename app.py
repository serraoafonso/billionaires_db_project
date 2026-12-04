import math
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)

from flask import Flask, abort, render_template, request
import db

APP = Flask(__name__)


# Pagina inicial
@APP.route('/')
def index():
    stats = {
        'billionaires': db.execute('SELECT COUNT(*) AS n FROM billionaires').fetchone()['n'],
        'countries': db.execute('SELECT COUNT(*) AS n FROM countries').fetchone()['n'],
        'states': db.execute('SELECT COUNT(*) AS n FROM states').fetchone()['n'],
        'industries': db.execute('SELECT COUNT(*) AS n FROM industries').fetchone()['n'],
        'organizations': db.execute('SELECT COUNT(*) AS n FROM organizations').fetchone()['n'],
        'wealth_sources': db.execute('SELECT COUNT(*) AS n FROM wealth_sources').fetchone()['n'],
    }
    return render_template('index.html', stats=stats)


# Bilionarios
@APP.route('/billionaires')
def list_billionaires():
    search = request.args.get('q', default='').strip()
    page = max(1, request.args.get('page', default=1, type=int))
    per_page = 100
    offset = (page - 1) * per_page
    pattern = f'%{search}%'

    total = db.execute(
        'SELECT COUNT(*) AS n FROM billionaires WHERE full_name LIKE ?',
        [pattern]
    ).fetchone()['n']

    billionaires = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million,
               b.age, b.self_made,
               c.country_id, c.name AS country_name,
               i.industry_id, i.name AS industry_name,
               o.organization_id, o.name AS organization_name
        FROM billionaires b
        JOIN countries c ON b.citizenship_country_id = c.country_id
        JOIN industries i ON b.industry_id = i.industry_id
        LEFT JOIN organizations o ON b.organization_id = o.organization_id
        WHERE b.full_name LIKE ?
        ORDER BY b.rank ASC, b.full_name ASC
        LIMIT ? OFFSET ?
    """, [pattern, per_page, offset]).fetchall()

    total_pages = max(1, math.ceil(total / per_page))
    return render_template(
        'billionaires.html',
        billionaires=billionaires,
        search=search,
        page=page,
        total=total,
        total_pages=total_pages,
    )


@APP.route('/billionaires/<int:id>')
def get_billionaire(id):
    billionaire = db.execute("""
        SELECT b.*,
               cc.name AS citizenship_name,
               rc.name AS residence_name,
               s.name AS state_name,
               s.region AS state_region,
               i.name AS industry_name,
               o.name AS organization_name
        FROM billionaires b
        JOIN countries cc ON b.citizenship_country_id = cc.country_id
        LEFT JOIN countries rc ON b.residence_country_id = rc.country_id
        LEFT JOIN states s ON b.residence_state_id = s.state_id
        JOIN industries i ON b.industry_id = i.industry_id
        LEFT JOIN organizations o ON b.organization_id = o.organization_id
        WHERE b.billionaire_id = ?
    """, [id]).fetchone()

    if billionaire is None:
        abort(404)

    sources = db.execute("""
        SELECT ws.source_id, ws.name
        FROM billionaire_sources bs
        JOIN wealth_sources ws ON bs.source_id = ws.source_id
        WHERE bs.billionaire_id = ?
        ORDER BY ws.name ASC
    """, [id]).fetchall()

    return render_template('billionaire.html', b=billionaire, sources=sources)


# Paises
@APP.route('/countries')
def list_countries():
    countries = db.execute("""
        SELECT c.country_id, c.name, c.gdp_usd, c.population, c.life_expectancy,
               COUNT(b.billionaire_id) AS billionaire_count
        FROM countries c
        LEFT JOIN billionaires b ON b.citizenship_country_id = c.country_id
        GROUP BY c.country_id
        ORDER BY billionaire_count DESC, c.name ASC
    """).fetchall()
    return render_template('countries.html', countries=countries)


@APP.route('/countries/<int:id>')
def get_country(id):
    country = db.execute(
        'SELECT * FROM countries WHERE country_id = ?',
        [id]
    ).fetchone()

    if country is None:
        abort(404)

    states = db.execute("""
        SELECT s.state_id, s.name, s.region,
               COUNT(b.billionaire_id) AS billionaire_count
        FROM states s
        LEFT JOIN billionaires b ON b.residence_state_id = s.state_id
        WHERE s.country_id = ?
        GROUP BY s.state_id
        ORDER BY billionaire_count DESC, s.name ASC
    """, [id]).fetchall()

    citizens = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million,
               i.industry_id, i.name AS industry_name
        FROM billionaires b
        JOIN industries i ON b.industry_id = i.industry_id
        WHERE b.citizenship_country_id = ?
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """, [id]).fetchall()

    residents = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million,
               cc.country_id AS citizenship_id, cc.name AS citizenship_name,
               s.state_id, s.name AS state_name,
               i.industry_id, i.name AS industry_name
        FROM billionaires b
        JOIN countries cc ON b.citizenship_country_id = cc.country_id
        LEFT JOIN states s ON b.residence_state_id = s.state_id
        JOIN industries i ON b.industry_id = i.industry_id
        WHERE b.residence_country_id = ?
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """, [id]).fetchall()

    return render_template(
        'country.html',
        country=country,
        states=states,
        citizens=citizens,
        residents=residents,
    )


# Estados (EUA)
@APP.route('/states')
def list_states():
    states = db.execute("""
        SELECT s.state_id, s.name, s.region,
               c.country_id, c.name AS country_name,
               COUNT(b.billionaire_id) AS billionaire_count,
               COALESCE(SUM(b.net_worth_million), 0) AS total_worth
        FROM states s
        JOIN countries c ON s.country_id = c.country_id
        LEFT JOIN billionaires b ON b.residence_state_id = s.state_id
        GROUP BY s.state_id
        ORDER BY billionaire_count DESC, s.name ASC
    """).fetchall()
    return render_template('states.html', states=states)


@APP.route('/states/<int:id>')
def get_state(id):
    state = db.execute("""
        SELECT s.state_id, s.name, s.region,
               c.country_id, c.name AS country_name
        FROM states s
        JOIN countries c ON s.country_id = c.country_id
        WHERE s.state_id = ?
    """, [id]).fetchone()

    if state is None:
        abort(404)

    billionaires = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million,
               b.residence_city,
               c.country_id, c.name AS citizenship_name,
               i.industry_id, i.name AS industry_name
        FROM billionaires b
        JOIN countries c ON b.citizenship_country_id = c.country_id
        JOIN industries i ON b.industry_id = i.industry_id
        WHERE b.residence_state_id = ?
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """, [id]).fetchall()

    return render_template('state.html', state=state, billionaires=billionaires)


# Industrias
@APP.route('/industries')
def list_industries():
    industries = db.execute("""
        SELECT i.industry_id, i.name,
               COUNT(b.billionaire_id) AS billionaire_count,
               COALESCE(SUM(b.net_worth_million), 0) AS total_worth
        FROM industries i
        LEFT JOIN billionaires b ON b.industry_id = i.industry_id
        GROUP BY i.industry_id
        ORDER BY total_worth DESC, i.name ASC
    """).fetchall()
    return render_template('industries.html', industries=industries)


@APP.route('/industries/<int:id>')
def get_industry(id):
    industry = db.execute(
        'SELECT * FROM industries WHERE industry_id = ?',
        [id]
    ).fetchone()

    if industry is None:
        abort(404)

    billionaires = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million,
               c.country_id, c.name AS country_name,
               o.organization_id, o.name AS organization_name
        FROM billionaires b
        JOIN countries c ON b.citizenship_country_id = c.country_id
        LEFT JOIN organizations o ON b.organization_id = o.organization_id
        WHERE b.industry_id = ?
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """, [id]).fetchall()

    return render_template('industry.html', industry=industry, billionaires=billionaires)


# Organizacoes
@APP.route('/organizations')
def list_organizations():
    organizations = db.execute("""
        SELECT o.organization_id, o.name,
               COUNT(b.billionaire_id) AS billionaire_count,
               COALESCE(SUM(b.net_worth_million), 0) AS total_worth
        FROM organizations o
        LEFT JOIN billionaires b ON b.organization_id = o.organization_id
        GROUP BY o.organization_id
        ORDER BY billionaire_count DESC, total_worth DESC, o.name ASC
    """).fetchall()
    return render_template('organizations.html', organizations=organizations)


@APP.route('/organizations/<int:id>')
def get_organization(id):
    organization = db.execute(
        'SELECT organization_id, name FROM organizations WHERE organization_id = ?',
        [id]
    ).fetchone()

    if organization is None:
        abort(404)

    billionaires = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million, b.title,
               c.country_id, c.name AS country_name,
               i.industry_id, i.name AS industry_name
        FROM billionaires b
        JOIN countries c ON b.citizenship_country_id = c.country_id
        JOIN industries i ON b.industry_id = i.industry_id
        WHERE b.organization_id = ?
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """, [id]).fetchall()

    return render_template('organization.html', organization=organization, billionaires=billionaires)


# Fontes de riqueza
@APP.route('/wealth_sources')
def list_wealth_sources():
    search = request.args.get('q', default='').strip()
    pattern = f'%{search}%'

    sources = db.execute("""
        SELECT ws.source_id, ws.name,
               COUNT(bs.billionaire_id) AS billionaire_count
        FROM wealth_sources ws
        LEFT JOIN billionaire_sources bs ON ws.source_id = bs.source_id
        WHERE ws.name LIKE ?
        GROUP BY ws.source_id
        ORDER BY billionaire_count DESC, ws.name ASC
    """, [pattern]).fetchall()

    return render_template('wealth_sources.html', sources=sources, search=search)


@APP.route('/wealth_sources/<int:id>')
def get_wealth_source(id):
    source = db.execute(
        'SELECT source_id, name FROM wealth_sources WHERE source_id = ?',
        [id]
    ).fetchone()

    if source is None:
        abort(404)

    billionaires = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million,
               c.country_id, c.name AS country_name,
               i.industry_id, i.name AS industry_name
        FROM billionaire_sources bs
        JOIN billionaires b ON bs.billionaire_id = b.billionaire_id
        JOIN countries c ON b.citizenship_country_id = c.country_id
        JOIN industries i ON b.industry_id = i.industry_id
        WHERE bs.source_id = ?
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """, [id]).fetchall()

    return render_template('wealth_source.html', source=source, billionaires=billionaires)


# Interrogacoes SQL (1 a 10)
@APP.route('/queries/1')
def query1():
    rows = db.execute("""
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
        LIMIT 10
    """).fetchall()
    return render_template('query1.html', rows=rows)


@APP.route('/queries/2')
def query2():
    rows = db.execute("""
        SELECT c.country_id,
               c.name AS country,
               COUNT(*) AS num_billionaires,
               SUM(b.net_worth_million) AS total_net_worth_million,
               ROUND(AVG(b.net_worth_million), 1) AS avg_net_worth_million
        FROM billionaires b
        JOIN countries c ON c.country_id = b.citizenship_country_id
        GROUP BY c.country_id, c.name
        HAVING COUNT(*) >= 10
        ORDER BY total_net_worth_million DESC
    """).fetchall()
    return render_template('query2.html', rows=rows)


@APP.route('/queries/3')
def query3():
    rows = db.execute("""
        SELECT i.industry_id,
               i.name AS industry,
               COUNT(*) AS num_billionaires,
               ROUND(AVG(b.age), 1) AS avg_age,
               ROUND(100.0 * SUM(b.self_made) / COUNT(*), 1) AS self_made_pct
        FROM industries i
        JOIN billionaires b ON b.industry_id = i.industry_id
        GROUP BY i.industry_id, i.name
        ORDER BY self_made_pct DESC
    """).fetchall()
    return render_template('query3.html', rows=rows)


@APP.route('/queries/4')
def query4():
    rows = db.execute("""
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
        ORDER BY num_sources DESC, b.net_worth_million DESC
    """).fetchall()
    return render_template('query4.html', rows=rows)


@APP.route('/queries/5')
def query5():
    rows = db.execute("""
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
        ORDER BY b.net_worth_million DESC
    """).fetchall()
    return render_template('query5.html', rows=rows)


@APP.route('/queries/6')
def query6():
    rows = db.execute("""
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
        ORDER BY b.net_worth_million DESC
    """).fetchall()
    return render_template('query6.html', rows=rows)


@APP.route('/queries/7')
def query7():
    rows = db.execute("""
        SELECT b.billionaire_id,
               b.full_name,
               b.net_worth_million,
               i.industry_id,
               i.name AS industry,
               ROUND((
                   SELECT AVG(b2.net_worth_million)
                   FROM billionaires b2
                   WHERE b2.industry_id = b.industry_id
               ), 1) AS industry_avg_million
        FROM billionaires b
        JOIN industries i ON i.industry_id = b.industry_id
        WHERE b.self_made = 1
          AND b.net_worth_million >= 10 * (
              SELECT AVG(b2.net_worth_million)
              FROM billionaires b2
              WHERE b2.industry_id = b.industry_id
          )
        ORDER BY b.net_worth_million DESC
    """).fetchall()
    return render_template('query7.html', rows=rows)


@APP.route('/queries/8')
def query8():
    rows = db.execute("""
        SELECT s.state_id,
               s.name AS state,
               s.region,
               COUNT(b.billionaire_id) AS num_billionaires,
               COALESCE(SUM(b.net_worth_million), 0) AS total_net_worth_million
        FROM states s
        LEFT JOIN billionaires b ON b.residence_state_id = s.state_id
        GROUP BY s.state_id, s.name, s.region
        ORDER BY num_billionaires DESC, s.name
    """).fetchall()
    return render_template('query8.html', rows=rows)


@APP.route('/queries/9')
def query9():
    rows = db.execute("""
        SELECT c.country_id,
               c.name AS country,
               (
                   SELECT COUNT(*)
                   FROM billionaires b
                   WHERE b.citizenship_country_id = c.country_id
               ) AS num_billionaires
        FROM countries c
        WHERE EXISTS (
            SELECT 1
            FROM billionaires b
            WHERE b.citizenship_country_id = c.country_id
        )
          AND NOT EXISTS (
            SELECT 1
            FROM billionaires b
            WHERE b.citizenship_country_id = c.country_id
              AND b.self_made = 1
        )
        ORDER BY num_billionaires DESC, c.name
    """).fetchall()
    return render_template('query9.html', rows=rows)


@APP.route('/queries/10')
def query10():
    rows = db.execute("""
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
        ORDER BY billionaires_per_million DESC
    """).fetchall()
    return render_template('query10.html', rows=rows)


# Erro 404
@APP.errorhandler(404)
def page_not_found(_error):
    return render_template('404.html'), 404
