from datetime import date

from fastapi import FastAPI

from search_sync import run_search


app = FastAPI()


@app.get("/search")
async def search(origin: str, destination: str, date: date):
    # Для эксперимента поменяли только тип обработчика.
    return run_search(origin, destination, date)


@app.get("/health")
async def health():
    return {"status": "ok"}
