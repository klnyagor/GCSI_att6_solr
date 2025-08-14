import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
import pysolr

DATABASE_URL = os.getenv("DATABASE_URL")
SOLR_URL = os.getenv("SOLR_URL")

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
solr = pysolr.Solr(SOLR_URL, timeout=10)

class CBO(db.Model):
    __tablename__ = "cbo"
    codigo = db.Column(db.String(10), primary_key=True)
    titulo = db.Column(db.Text, nullable=False)

# Função para buscar todos os CBOs do banco
def fetch_cbos_from_db():
    rows = CBO.query.order_by(CBO.codigo).all()
    return [{"id": r.codigo, "codigo": r.codigo, "titulo": r.titulo} for r in rows]

# Cria fuzzy query
def make_fuzzy_query(q: str) -> str:
    terms = [t for t in q.strip().split() if t]
    if not terms:
        return ""
    return " ".join(f"{t}~2" for t in terms)

@app.get("/cbos")
def search_cbos():
    termo = request.args.get("titulo", "").strip()
    if not termo:
        return jsonify({"error": "Parâmetro 'titulo' é obrigatório"}), 400

    q = make_fuzzy_query(termo)
    params = {
        "defType": "edismax",
        "qf": "titulo^2",
        "rows": 50,
    }
    results = solr.search(q, **params)
    docs = [{"codigo": d.get("codigo"), "titulo": d.get("titulo")} for d in results]
    return jsonify({"total": results.hits, "items": docs})

@app.post("/cbos/reindex")
def reindex_cbos():
    data = fetch_cbos_from_db()
    if not data:
        return jsonify({"indexed": 0, "message": "Sem dados na tabela cbo"}), 200

    try:
        solr.delete(q="*:*")
    except Exception:
        pass

    solr.add(data, commit=True)
    return jsonify({"indexed": len(data)})

if __name__ == "__main__":
    # Cria as tabelas caso não existam
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000)
