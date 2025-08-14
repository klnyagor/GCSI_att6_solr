
---

##### Atividade 6 - Disciplina: Gerência e Configuração de Serviços para Internet
Grupo:
- Luna Alves
- Yagor Kalenieves

---
# Projeto CBO (Flask + Postgres + Solr)

Este projeto é um exemplo simples que integra **Flask**, **PostgreSQL** e **Apache Solr** usando **Docker** e **docker-compose**.
Ele permite armazenar dados de CBOs (Código Brasileiro de Ocupações) no banco, indexar esses dados no Solr e realizar buscas tolerantes a erros de digitação.

---

## Como executar e testar

### Pré-requisitos

* Docker e Docker Compose instalados.

### 1) Suba os containers

No diretório do projeto:

```bash
docker compose up --build -d
```

Isso sobe:

* **cbo\_db** (Postgres),
* **solr** (Solr, com core `cbo_core` criado automaticamente),
* **cbo\_web** (Flask).

### 2) Popular o banco (a partir do CSV)

Execute:

```bash
docker compose exec web python init_db.py
```

O script:

* Detecta o encoding do `cbo.csv` com **chardet**,
* Cria a tabela `cbo` (se não existir),
* Insere os registros do CSV.

### 3) Indexar no Solr (a partir do Postgres)

Chame o endpoint de reindexação:

```bash
curl -X POST http://localhost:5000/cbos/reindex
```

Resposta esperada (exemplo):

```json
{"indexed": 3}
```

### 4) Consultar (com tolerância a erro de digitação)

Busque por título (parâmetro `titulo`):

```bash
curl "http://localhost:5000/cbos?titulo=Analistaa"
```

Se existir “Analista de Sistemas”, a busca fuzzy tende a retornar.

### 5) (Opcional) Ver o painel do Solr

Abra: `http://localhost:8983`, escolha o core `cbo_core` e visualize os documentos.

---

## Uso do Apache Solr no Projeto

### O que é o Apache Solr

O **Apache Solr** é uma plataforma de busca baseada no **Apache Lucene**, que permite criar índices de documentos e realizar consultas rápidas, complexas e escaláveis.

Principais características:

* Suporte a **busca full-text**
* **Filtros**, **facetas** e **ordenação**
* **Fuzzy Search** (busca tolerante a erros de digitação)
* Consulta via **HTTP API** (JSON/XML)

### Como é utilizado neste projeto

1. O CSV é importado para o banco (`init_db.py`) usando **Flask-SQLAlchemy**.
2. A rota `POST /cbos/reindex` busca os dados do banco e envia para o Solr usando `pysolr`.
3. A rota `GET /cbos?titulo=<termo>` realiza a consulta fuzzy no índice Solr.

### Fuzzy Search

O **Fuzzy Search** permite encontrar resultados mesmo que o termo pesquisado tenha erros de digitação.
No Solr, cada termo recebe `~2`, indicando tolerância a até 2 alterações (troca, inserção ou remoção de caracteres).

Exemplo de uso no código:

```python
def make_fuzzy_query(q: str) -> str:
    terms = [t for t in q.strip().split() if t]
    return " ".join(f"{t}~2" for t in terms)
```

---

## Configuração no docker-compose

```yaml
solr:
  image: solr:9
  container_name: solr
  ports:
    - "8983:8983"
  command:
    - solr-precreate
    - cbo_core
```

* `solr-precreate cbo_core` cria o core `cbo_core` na inicialização.
* Esse core armazena e indexa os documentos enviados pela aplicação Flask.

---

## Construção do projeto
### Estrutura de arquivos

```
.
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── init_db.py
└── web/
    └── app.py
```
---
### `docker-compose.yml`

Define três serviços:

* **web** → aplicação Flask

  * `build: .` usa o Dockerfile da raiz.
  * `container_name: cbo_web`.
  * `depends_on`: aguarda `cbo_db` e `solr` subirem.
  * `ports`: expõe `5000:5000`.
  * `environment`:

    * `DATABASE_URL=postgresql+psycopg2://postgres:postgres@cbo_db:5432/cbo_db`
    * `SOLR_URL=http://solr:8983/solr/cbo_core`

* **cbo\_db** → PostgreSQL

  * `image: postgres:15`
  * Credenciais via `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`.
  * `ports`: expõe `5432:5432`.
  * `volumes`: `cbo_data` para persistência.

* **solr** → Apache Solr

  * `image: solr:9`
  * `ports`: expõe `8983:8983`
  * `command: ["solr-precreate", "cbo_core"]`

* **volumes**

  * `cbo_data`: persiste dados do Postgres entre reinícios.

---

### `Dockerfile`

Imagem da aplicação Flask:

* Base: `python:3.11-slim`
* `WORKDIR /app`
* Instala dependências via `requirements.txt`
* Copia código do projeto
* CMD:

  ```bash
  flask --app web/app.py run --host=0.0.0.0
  ```

---

### `requirements.txt`

Bibliotecas Python:

* `flask==3.1.1` — framework web
* `flask-sqlalchemy==3.0.3` — ORM integrado ao Flask
* `pysolr==3.10.0` — cliente Solr
* `psycopg2-binary==2.9.10` — driver PostgreSQL
* `chardet==5.2.0` — detecção de encoding do CSV

---

### `init_db.py`

Script que popula o banco a partir do CSV:

* Detecta encoding do CSV usando **chardet**
* Cria a tabela `cbo` (se não existir)
* Lê CSV delimitado por `;`
* Insere cada registro no banco usando **Flask-SQLAlchemy** (`db.session.merge` evita duplicidade)

---

### `web/app.py`

Aplicação Flask:

* **Model `CBO`** usando Flask-SQLAlchemy

  ```python
  class CBO(db.Model):
      __tablename__ = "cbo"
      codigo = db.Column(db.String(10), primary_key=True)
      titulo = db.Column(db.Text, nullable=False)
  ```
* **GET /cbos?titulo=<termo>** → busca fuzzy no Solr
* **POST /cbos/reindex** → indexa dados do banco para o Solr
* **make\_fuzzy\_query** → adiciona `~2` aos termos para permitir correção automática de erros de digitação

---
