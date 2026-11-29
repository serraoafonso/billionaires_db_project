# 2. Implementação da Base de Dados

## 2.1 Definição e povoamento das tabelas

### Definição da base de dados

A base de dados foi implementada em SQLite, seguindo o modelo relacional apresentado na Secção 1.2.

A criação das sete tabelas foi realizada através do ficheiro `sql/schema.sql`, no qual foram definidos os atributos, tipos de dados, chaves primárias, chaves estrangeiras e restrições de integridade.

Foram utilizadas as seguintes restrições:

- `PRIMARY KEY`: identificação única dos registos.
- `FOREIGN KEY`: estabelecimento de relações entre tabelas.
- `NOT NULL`: preenchimento obrigatório de determinados atributos.
- `UNIQUE`: prevenção de valores duplicados nos atributos de catálogo.
- `CHECK`: validação dos valores de determinados atributos.

A verificação das chaves estrangeiras foi ativada através da instrução `PRAGMA foreign_keys = ON`.

### Análise e preparação dos dados

O ficheiro original `Billionaires.tsv` contém 2640 registos e 35 atributos. A análise inicial permitiu identificar valores em falta, inconsistências de formatação e atributos com múltiplos valores. Não foram encontradas linhas totalmente duplicadas.

Alguns dos principais valores em falta encontram-se apresentados na tabela seguinte:

| Atributo original | Valores em falta |
|---|---:|
| organization | 2315 |
| title | 2301 |
| state | 1887 |
| birthDate | 76 |
| city | 72 |
| age | 65 |
| country | 38 |
| firstName | 3 |

Os registos com informação em falta foram preservados, sendo utilizados valores `NULL` nos atributos opcionais.

### Limpeza e transformação dos dados

A limpeza dos dados foi realizada através da biblioteca Pandas, em Python, sem modificar o ficheiro original.

Foram efetuadas as seguintes transformações:

- Remoção dos símbolos monetários e separadores de milhares da coluna `gdp_country`, permitindo a sua conversão para valores inteiros.
- Conversão das datas de nascimento para o formato `YYYY-MM-DD`.
- Conversão dos valores booleanos de `selfMade` para os valores inteiros 0 e 1.
- Correção das regiões dos estados através da identificação da região mais frequente de cada estado, resolvendo valores em falta e a inconsistência identificada na Califórnia.
- Correção adicional da região do Wyoming, de `South` para `West`.
- Separação das múltiplas fontes de riqueza existentes na coluna `source`.
- Uniformização das fontes de riqueza através da conversão para minúsculas e remoção de espaços desnecessários.
- Eliminação de eventuais fontes de riqueza repetidas na associação de cada bilionário.
- Conversão dos valores em falta para `None` em Python, posteriormente armazenados como `NULL` em SQLite.

Na definição das restrições foram também considerados os indicadores com percentagens superiores a 100% e os valores negativos da variação do índice de preços no consumidor.

### Povoamento da base de dados

O povoamento foi automatizado através do script `scripts/populate.py`, utilizando as bibliotecas Pandas e SQLite3.

O script permite recriar a base de dados `billionaires.db` a partir do dataset original e do ficheiro `schema.sql`, tornando o processo reprodutível.

A inserção dos dados respeitou as dependências entre tabelas, seguindo a ordem:

1. countries
2. states
3. industries
4. organizations
5. wealth_sources
6. billionaires
7. billionaire_sources

Foram utilizados dicionários Python para estabelecer a correspondência entre os nomes das entidades e os respetivos identificadores, permitindo atribuir corretamente as chaves estrangeiras.

As instruções de inserção foram parametrizadas através de `?`.

### Resultados do povoamento

Após a execução do script, foram obtidas as seguintes contagens:

| Tabela | Número de registos |
|---|---:|
| countries | 89 |
| states | 45 |
| industries | 18 |
| organizations | 294 |
| wealth_sources | 767 |
| billionaires | 2640 |
| billionaire_sources | 3015 |
| **Total** | **6868** |

Todos os 2640 registos de bilionários presentes no dataset original foram preservados.

A tabela associativa `billionaire_sources` contém 3015 registos, permitindo representar a existência de múltiplas fontes de riqueza por bilionário.

### Validação da base de dados

Após o povoamento, foram realizados testes para verificar a integridade e consistência dos dados.

| Teste | Resultado |
|---|---|
| PRAGMA foreign_key_check | Sem violações |
| PRAGMA integrity_check | OK |
| Correspondência do número de bilionários com o dataset | 2640 registos |
| Bilionários sem fontes de riqueza | 0 |
| Verificação das contagens das tabelas | Sucesso |
| Consultas de validação no SQLiteStudio | Sucesso |
| Preservação dos valores em falta nos atributos verificados | Sucesso |

Os testes realizados confirmaram a integridade referencial e estrutural da base de dados, bem como a correta importação da totalidade dos registos de bilionários.

A base de dados resultante encontra-se disponível no ficheiro `billionaires.db`, na raiz do repositório, para utilização nas interrogações SQL e na aplicação Flask.