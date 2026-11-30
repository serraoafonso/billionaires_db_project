import math
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)

from flask import Flask, abort, render_template, request
import db

APP = Flask(__name__)


# ===========================================================================
# Página inicial (/)
# ===========================================================================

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


# ===========================================================================
# Entidade: Bilionários (/billionaires e /billionaires/<id>)
# ===========================================================================

@APP.route('/billionaires')
def list_billionaires():
    search = request.args.get('q', default='').strip()
    page = request.args.get('page', default=1, type=int)
    if page < 1:
        page = 1

    per_page = 100
    offset = (page - 1) * per_page

    if search:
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
    else:
        total = db.execute('SELECT COUNT(*) AS n FROM billionaires').fetchone()['n']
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
            ORDER BY b.rank ASC, b.full_name ASC
            LIMIT ? OFFSET ?
        """, [per_page, offset]).fetchall()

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


# ===========================================================================
# Entidade: Países (/countries e /countries/<id>)
# ===========================================================================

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


# ===========================================================================
# Entidade: Estados (/states e /states/<id>)
# ===========================================================================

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

    return render_template(
        'state.html',
        state=state,
        billionaires=billionaires,
    )


# ===========================================================================
# Entidade: Indústrias (/industries e /industries/<id>)
# ===========================================================================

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

    return render_template(
        'industry.html',
        industry=industry,
        billionaires=billionaires,
    )


# ===========================================================================
# Entidade: Organizações (/organizations e /organizations/<id>)
# ===========================================================================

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

    return render_template(
        'organization.html',
        organization=organization,
        billionaires=billionaires,
    )


# ===========================================================================
# Entidade: Fontes de Riqueza (/wealth_sources e /wealth_sources/<id>)
# ===========================================================================

@APP.route('/wealth_sources')
def list_wealth_sources():
    search = request.args.get('q', default='').strip()

    if search:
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
    else:
        sources = db.execute("""
            SELECT ws.source_id, ws.name,
                   COUNT(bs.billionaire_id) AS billionaire_count
            FROM wealth_sources ws
            LEFT JOIN billionaire_sources bs ON ws.source_id = bs.source_id
            GROUP BY ws.source_id
            ORDER BY billionaire_count DESC, ws.name ASC
        """).fetchall()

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

    return render_template(
        'wealth_source.html',
        source=source,
        billionaires=billionaires,
    )


# ===========================================================================
# As 10 Interrogações SQL (/queries/1 até /queries/10)
# TODO: Substituir pelas 10 interrogações entregues pela Pessoa 3 (sql/queries.sql)
# ===========================================================================

@APP.route('/queries/1')
def query1():
    min_worth = request.args.get('min_worth', default=20000, type=int)
    rows = db.execute("""
        SELECT b.billionaire_id, b.rank, b.full_name, b.net_worth_million,
               c.country_id, c.name AS country_name,
               i.industry_id, i.name AS industry_name
        FROM billionaires b
        JOIN countries c ON b.citizenship_country_id = c.country_id
        JOIN industries i ON b.industry_id = i.industry_id
        WHERE b.net_worth_million >= ?
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """, [min_worth]).fetchall()
    return render_template('query1.html', rows=rows, min_worth=min_worth)


@APP.route('/queries/2')
def query2():
    rows = db.execute("""
        SELECT c.country_id, c.name AS country_name,
               COUNT(b.billionaire_id) AS total_billionaires,
               SUM(b.net_worth_million) AS total_worth,
               ROUND(AVG(b.net_worth_million), 1) AS avg_worth
        FROM countries c
        JOIN billionaires b ON b.citizenship_country_id = c.country_id
        GROUP BY c.country_id, c.name
        ORDER BY total_worth DESC, c.name ASC
    """).fetchall()
    return render_template('query2.html', rows=rows)


@APP.route('/queries/3')
def query3():
    rows = db.execute("""
        SELECT b.billionaire_id, b.full_name, b.net_worth_million,
               i.industry_id, i.name AS industry_name,
               ROUND((
                   SELECT AVG(b2.net_worth_million)
                   FROM billionaires b2
                   WHERE b2.industry_id = b.industry_id
               ), 1) AS industry_avg
        FROM billionaires b
        JOIN industries i ON b.industry_id = i.industry_id
        WHERE b.self_made = 1
          AND b.net_worth_million > (
              SELECT AVG(b2.net_worth_million)
              FROM billionaires b2
              WHERE b2.industry_id = b.industry_id
          )
        ORDER BY b.net_worth_million DESC, b.full_name ASC
    """).fetchall()
    return render_template('query3.html', rows=rows)


# Rotas provisórias para Q4..Q10 até a Pessoa 3 entregar sql/queries.sql
@APP.route('/queries/<int:query_id>')
def query_todo(query_id):
    if query_id < 4 or query_id > 10:
        abort(404)
    return render_template('query_todo.html', query_id=query_id)


# ===========================================================================
# Página de erro 404
# ===========================================================================

@APP.errorhandler(404)
def page_not_found(_error):
    return render_template('404.html'), 404
