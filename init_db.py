import os
import csv
import chardet
from web.app import db, CBO, app

CSV_PATH = os.getenv("CSV_PATH", "cbo.csv")

def detect_encoding(file_path):
    with open(file_path, "rb") as f:
        raw = f.read()
    return chardet.detect(raw)["encoding"]

def init_db():
    with app.app_context():
        db.create_all()
        encoding = detect_encoding(CSV_PATH)
        with open(CSV_PATH, encoding=encoding) as f:
            reader = csv.DictReader(f, delimiter=";")
            for row in reader:
                if row.get("CODIGO") and row.get("TITULO"):
                    cbo = CBO(codigo=row["CODIGO"].strip(), titulo=row["TITULO"].strip())
                    db.session.merge(cbo)  # merge evita duplicidade
            db.session.commit()
        print("Banco de dados populado com sucesso.")

if __name__ == "__main__":
    init_db()
