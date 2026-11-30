# Billionaires Statistics - Projeto de Bases de Dados (CC2005)

Projeto da UC de Bases de Dados (FCUP) sobre o *Billionaires Statistics Dataset*. Inclui a modelação relacional em 3FN, o povoamento da base de dados em SQLite e uma aplicação web em Flask para consultar os dados e as interrogações SQL.

## Estrutura do projeto

- `app.py`, `db.py`, `server.py`, `templates/`, `static/` - Aplicação web em Flask.
- `billionaires.db` - Base de dados SQLite final.
- `sql/schema.sql` - Criação das tabelas e restrições.
- `sql/queries.sql` - As 10 interrogações SQL do projeto.
- `scripts/populate.py` - Script em Python para limpar o dataset e povoar a base de dados.
- `data/` - Ficheiro original do dataset (`Billionaires.tsv`).
- `docs/` - Diagramas ER/Relacional, secções do relatório e slides.

## Como correr a aplicação

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 server.py
```

Depois abrir no browser: http://127.0.0.1:9000

Para testar rapidamente a ligação à base de dados numa tabela:

```bash
python3 test_db_connection.py countries
```

## Rotas principais

- `/` - Página inicial com resumo das tabelas e lista das 10 interrogações.
- `/billionaires`, `/countries`, `/states`, `/industries`, `/organizations`, `/wealth_sources` - Listagem de cada entidade (com acesso ao detalhe `/<tabela>/<id>`).
- `/queries/1` a `/queries/10` - Execução das 10 interrogações SQL.
