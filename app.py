import os
from datetime import datetime

from flask import Flask, jsonify, request
from sqlalchemy import Column, DateTime, Integer, String, create_engine, func
from sqlalchemy.orm import declarative_base, sessionmaker

# --- строка подключения собирается из переменных окружения ---
DB_USER = os.environ["POSTGRES_USER"]
DB_PASSWORD = os.environ["POSTGRES_PASSWORD"]
DB_HOST = os.environ["POSTGRES_HOST"]
DB_PORT = os.environ.get("POSTGRES_PORT", "5432")
DB_NAME = os.environ["POSTGRES_DB"]

DATABASE_URL = (
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Visit(Base):
    __tablename__ = "visits"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    ip = Column(String(45), nullable=False)


# создание таблицы при старте приложения (п. I.5)
Base.metadata.create_all(engine)

app = Flask(__name__)


@app.route("/hello")
def hello():
    # IP клиента (учитываем X-Forwarded-For, если запрос идёт через прокси)
    ip = request.headers.get("X-Forwarded-For", request.remote_addr) or "unknown"
    if "," in ip:
        ip = ip.split(",")[0].strip()

    session = SessionLocal()
    try:
        session.add(Visit(created_at=datetime.utcnow(), ip=ip))
        session.commit()
    finally:
        session.close()

    return "Hello", 200


@app.route("/")
def index():
    session = SessionLocal()
    try:
        total = session.query(func.count(Visit.id)).scalar()
        last = session.query(Visit).order_by(Visit.id.desc()).limit(5).all()
        rows = "".join(
            f"<tr><td>{v.id}</td><td>{v.created_at}</td><td>{v.ip}</td></tr>"
            for v in last
        )
    finally:
        session.close()

    return f"""
    <html>
    <head>
      <title>Visits</title>
      <style>
        body {{ font-family: sans-serif; margin: 40px; }}
        table {{ border-collapse: collapse; }}
        td, th {{ border: 1px solid #ccc; padding: 6px 12px; }}
      </style>
    </head>
    <body>
      <h1>Visits service</h1>
      <p>Всего визитов: <b>{total}</b></p>
      <p>Проверить: <a href="/hello">/hello</a> &middot; <a href="/api/visits">/api/visits</a></p>
      <h3>Последние 5</h3>
      <table>
        <tr><th>id</th><th>created_at</th><th>ip</th></tr>
        {rows}
      </table>
    </body>
    </html>
    """


@app.route("/api/visits")
def api_visits():
    session = SessionLocal()
    try:
        visits = session.query(Visit).order_by(Visit.id.desc()).limit(50).all()
        return jsonify([
            {"id": v.id, "created_at": v.created_at.isoformat(), "ip": v.ip}
            for v in visits
        ])
    finally:
        session.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
    