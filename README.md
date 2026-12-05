# Billionaires Statistics

Projeto de Bases de Dados (CC2005, FCUP).

O nosso dataset é a lista de bilionários da Forbes de 2023. Fizemos o modelo ER e o relacional, passámos os dados para uma base de dados SQLite, escrevemos 10 queries e fizemos uma app em Flask para navegar nos dados.

O relatório está em `relatorio.docx`.

## Como correr

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 server.py
```

Depois é abrir http://127.0.0.1:9000 no browser. Corre o `server.py` dentro desta pasta, senão não encontra o `billionaires.db`.

A base de dados já vem feita. Se for preciso criá-la outra vez a partir do dataset:

```bash
python3 scripts/populate.py
```

## O que está em cada sítio

- `data/Billionaires.tsv` é o dataset original.
- `docs/` tem os diagramas ER e relacional, feitos no dbdia.
- `sql/schema.sql` cria as tabelas.
- `scripts/populate.py` limpa o dataset e enche as tabelas.
- `sql/queries.sql` tem as 10 queries.
- `app.py` tem as rotas da app. O `db.py` e o `server.py` vêm do esqueleto da cadeira.
- `templates/` e `static/` são as páginas HTML e o CSS.

## A base de dados

Tem 7 tabelas: `billionaires`, `countries`, `states`, `industries`, `organizations`, `wealth_sources` e `billionaire_sources`. A última liga cada bilionário às suas fontes de riqueza, porque no dataset vinham várias na mesma coluna (por exemplo "Tesla, SpaceX").

![Modelo relacional](docs/relational_diagram.png)

Antes de inserir, o `populate.py` arruma alguns dados: tira o `$` e as vírgulas do PIB, muda o formato das datas, passa o self-made para 0/1 e corrige as regiões de alguns estados que vinham erradas ou vazias.

## A app

A página inicial tem links para todas as tabelas e para as 10 queries. Cada tabela tem uma lista (por exemplo `/countries`) e uma página para cada registo (`/countries/<id>`), com links para os dados ligados. As queries estão em `/queries/1` a `/queries/10`.

## As 10 queries

1. Os 10 bilionários mais ricos
2. Riqueza por país (países com pelo menos 10 bilionários)
3. Percentagem de self-made por indústria
4. Bilionários com 3 ou mais fontes de riqueza
5. Bilionários que vivem fora do país de cidadania
6. O mais rico de cada país
7. Self-made com pelo menos 10 vezes a média da sua indústria
8. Bilionários por estado dos EUA
9. Países onde nenhum bilionário é self-made
10. Bilionários por milhão de habitantes

## Quem fez o quê

- David: modelo ER e relacional
- Henrique: tabelas e povoamento
- José: queries
- Afonso: app e juntar tudo
