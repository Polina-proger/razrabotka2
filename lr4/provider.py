import asyncio
import os
import random
from datetime import date

from fastapi import FastAPI, HTTPException

from flights import FIELDS, generate_flights


app = FastAPI()
CARRIER = os.getenv("CARRIER", "P1")
BASE_DELAY = float(os.getenv("BASE_DELAY", "0.3"))
JITTER = float(os.getenv("JITTER", "0.3"))
ERROR_RATE = float(os.getenv("ERROR_RATE", "0.05"))
SLOW_RATE = float(os.getenv("SLOW_RATE", "0"))
SLOW_DELAY = float(os.getenv("SLOW_DELAY", "3"))
FLIGHTS_PER_DAY = int(os.getenv("FLIGHTS_PER_DAY", "500"))


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/flights")
async def flights(date: date):
    # Случайность ответа отделена от генератора расписания.
    roll = random.random()
    slow = roll < SLOW_RATE
    delay = SLOW_DELAY if slow else BASE_DELAY * random.uniform(1 - JITTER, 1 + JITTER)
    await asyncio.sleep(delay)
    if SLOW_RATE <= roll < SLOW_RATE + ERROR_RATE:
        raise HTTPException(500, "Ошибка поставщика")
    return [dict(zip(FIELDS, row)) for row in generate_flights(date, CARRIER, FLIGHTS_PER_DAY)]
