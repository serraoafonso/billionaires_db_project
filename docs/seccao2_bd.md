# 2. Implementação da Base de Dados

## 2.1 Definição e povoamento das tabelas

### Criação das tabelas

A base de dados foi criada em SQLite a partir de `sql/schema.sql`, seguindo o modelo relacional da Secção 1.2. Ativámos a validação de chaves estrangeiras com `PRAGMA foreign_keys = ON` e usámos restrições `PRIMARY KEY`, `FOREIGN KEY`, `NOT NULL`, `UNIQUE` e `CHECK` (por exemplo, para valores não negativos, coordenadas válidas, género `M`/`F`, `self_made` em `{0, 1}`, regiões dos EUA e valores válidos de `status`). Nas restrições dos indicadores de país permitimos percentagens acima de 100% e valores negativos em `cpi_change`, de acordo com os dados reais.

### Análise e limpeza dos dados

O ficheiro original `data/Billionaires.tsv` tem 2.640 linhas e 35 colunas, sem linhas totalmente duplicadas, mas com vários valores em falta nos campos opcionais:

| Coluna original | Valores em falta |
| --- | ---: |
| `organization` | 2315 |
| `title` | 2301 |
| `state` | 1887 |
| `birthDate` | 76 |
| `city` | 72 |
| `age` | 65 |
| `country` | 38 |
| `firstName` | 3 |

Estes registos foram todos mantidos, gravando `NULL` nos campos em falta. Antes da inserção, o script `scripts/populate.py` (em Python com `pandas` e `sqlite3`) aplica as seguintes limpezas sem alterar o ficheiro original:

- Remove `$` e `,` de `gdp_country` e converte para inteiro.
- Converte `birthDate` para o formato `YYYY-MM-DD`.
- Converte `selfMade` de booleano para `0` ou `1`.
- Uniformiza a região de cada estado dos EUA usando a região mais frequente (corrigindo os 7 casos em falta e o erro da Califórnia) e corrige Wyoming de `South` para `West`.
- Separa a coluna `source` por vírgulas, remove espaços, passa para minúsculas e elimina duplicados por bilionário.
- Converte valores em falta para `None` (`NULL` no SQLite).

### Povoamento e contagens finais

Para respeitar as chaves estrangeiras, `scripts/populate.py` recria `billionaires.db` na raiz do projeto e insere as tabelas por ordem: `countries`, `states`, `industries`, `organizations`, `wealth_sources`, `billionaires` e `billionaire_sources`, sempre com queries parametrizadas (`?`).

| Tabela | Registos |
| --- | ---: |
| `countries` | 89 |
| `states` | 45 |
| `industries` | 18 |
| `organizations` | 294 |
| `wealth_sources` | 767 |
| `billionaires` | 2640 |
| `billionaire_sources` | 3015 |
| **Total** | **6868** |

### Validação

No final do povoamento verificámos:
- `PRAGMA foreign_key_check`: 0 erros.
- `PRAGMA integrity_check`: `ok`.
- Contagem de `billionaires`: 2.640 (todos os registos do dataset preservados).
- Bilionários sem fonte de riqueza associada: 0.
- Verificação manual das tabelas e valores `NULL` no SQLiteStudio.
