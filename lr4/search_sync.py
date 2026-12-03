from datetime import date
from time import monotonic, sleep

import requests
from fastapi import FastAPI
from sqlalchemy import create_engine
from urllib3.util import Timeout

from search_common import (BUDGET, DB_URL, PROVIDERS, RETRY_PAUSE, SELECT_DAY,
                           day_bounds, make_response, unpack_flights)


app = FastAPI()
engine = create_engine(DB_URL)


def load_day(day):
    with engine.connect() as conn:
        rows = conn.execute(SELECT_DAY, day_bounds(day)).mappings()
        return [dict(row) for row in rows]


def fetch_provider(url, day):
    deadline = monotonic() + BUDGET
    for attempt in range(2):
        remaining = deadline - monotonic()
        if remaining <= 0:
            break
        try:
            response = requests.get(url, params={"date": day.isoformat()},
                                    timeout=Timeout(total=remaining), allow_redirects=False)
            response.raise_for_status()
            flights = unpack_flights(response.json())
            return flights if monotonic() < deadline else None
        except (requests.RequestException, ValueError, TypeError, KeyError):
            if attempt == 0 and deadline - monotonic() > RETRY_PAUSE:
                sleep(RETRY_PAUSE)
            else:
                return None
    return None


def run_search(origin, destination, day):
    started = monotonic()
    own = load_day(day)
    remote = {name: fetch_provider(url, day) for name, url in PROVIDERS.items()}
    return make_response(own, remote, origin, destination, started)


@app.get("/search")
def search(origin: str, destination: str, date: date):
    return run_search(origin, destination, date)


@app.get("/health")
def health():
    return {"status": "ok"}
