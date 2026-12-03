import os
from datetime import datetime, time, timedelta
from time import monotonic

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import text

from flights import find_routes


PROVIDERS = {name: f"http://{name.lower()}:8000/flights" for name in ("P1", "P2", "P3")}
DB_URL = os.environ["DB_URL"]
BUDGET, RETRY_PAUSE = 2.0, 0.2
SELECT_DAY = text("""SELECT * FROM flights WHERE depart_at >= :start AND depart_at < :end""")


def day_bounds(day):
    start = datetime.combine(day, time.min)
    return {"start": start, "end": start + timedelta(days=1)}


def unpack_flights(rows):
    for row in rows:
        for key in ("depart_at", "arrive_at"):
            row[key] = datetime.fromisoformat(row[key])
    return rows


def make_response(own, remote, origin, destination, started):
    missing = [name for name, flights in remote.items() if flights is None]
    flights = own + [row for group in remote.values() if group for row in group]
    unavailable = not own and len(missing) == len(PROVIDERS)
    routes = find_routes(flights, origin.upper(), destination.upper())
    payload = jsonable_encoder({"routes": routes, "unavailable_providers": missing})
    payload["time_ms"] = round((monotonic() - started) * 1000, 1)
    if unavailable:
        payload["message"] = "Поиск временно недоступен"
    return JSONResponse(payload, status_code=503 if unavailable else 200)
