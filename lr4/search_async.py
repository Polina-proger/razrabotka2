import asyncio
from contextlib import asynccontextmanager
from datetime import date
from time import monotonic

import httpx
from fastapi import FastAPI, Request
from sqlalchemy.ext.asyncio import create_async_engine

from search_common import (BUDGET, DB_URL, PROVIDERS, RETRY_PAUSE, SELECT_DAY,
                           day_bounds, make_response, unpack_flights)


@asynccontextmanager
async def lifespan(app):
    engine = create_async_engine(DB_URL.replace("+psycopg", "+asyncpg", 1))
    try:
        async with httpx.AsyncClient(timeout=None, trust_env=False) as client:
            app.state.engine = engine
            app.state.client = client
            yield
    finally:
        await engine.dispose()


app = FastAPI(lifespan=lifespan)


async def load_day(engine, day):
    async with engine.connect() as conn:
        rows = await conn.execute(SELECT_DAY, day_bounds(day))
        return [dict(row) for row in rows.mappings()]


async def fetch_provider(client, url, day):
    try:
        # В бюджет входят обе попытки и пауза между ними.
        async with asyncio.timeout(BUDGET) as budget:
            loop = asyncio.get_running_loop()
            for attempt in range(2):
                try:
                    response = await client.get(url, params={"date": day.isoformat()})
                    response.raise_for_status()
                    flights = unpack_flights(response.json())
                    return flights if loop.time() < budget.when() else None
                except (httpx.HTTPError, ValueError, TypeError, KeyError):
                    if attempt == 0 and budget.when() - loop.time() > RETRY_PAUSE:
                        await asyncio.sleep(RETRY_PAUSE)
                    else:
                        return None
    except TimeoutError:
        return None


@app.get("/search")
async def search(origin: str, destination: str, date: date, request: Request):
    started = monotonic()
    state = request.app.state
    own, *groups = await asyncio.gather(
        load_day(state.engine, date),
        *(fetch_provider(state.client, url, date) for url in PROVIDERS.values()),
    )
    return make_response(own, dict(zip(PROVIDERS, groups)), origin, destination, started)


@app.get("/health")
async def health():
    return {"status": "ok"}
