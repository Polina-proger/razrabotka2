from collections import defaultdict
from datetime import date, datetime, time, timedelta
from heapq import nsmallest
from random import Random


AIRPORTS = tuple("OVB SVO DME VKO LED KZN SVX UFA KUF GOJ PEE CEK OMS TJM "
                 "KEJ TOF BAX KJA IKT UUD HTA YKS KHV VVO PKC AER MRV VOG RTW MCX".split())
FIRST_DAY = date(2026, 11, 1)
DAYS = 120
FIELDS = ("carrier", "flight_no", "origin", "destination", "depart_at", "arrive_at", "price")


def generate_flights(day, carrier, count):
    # Один и тот же перевозчик и дата дают одно и то же расписание.
    rng = Random(f"lr4:{carrier}:{day}")
    midnight = datetime.combine(day, time.min)
    for number in range(1, count + 1):
        origin, destination = rng.sample(AIRPORTS, 2)
        depart = midnight + timedelta(minutes=rng.randrange(1440))
        arrive = depart + timedelta(minutes=rng.randint(60, 360))
        yield (carrier, number, origin, destination, depart, arrive, rng.randint(3000, 24000))


def find_routes(flights, origin, destination):
    """Поиск по готовому списку рейсов за день без сетевых и SQL-вызовов."""
    outgoing = defaultdict(list)
    for flight in flights:
        outgoing[flight["origin"]].append(flight)
    min_wait, max_wait = timedelta(hours=1), timedelta(hours=6)

    def walk(airport, visited, legs, price, last_arrival=None):
        for flight in outgoing[airport]:
            target = flight["destination"]
            if target in visited:
                continue
            if last_arrival is not None:
                wait = flight["depart_at"] - last_arrival
                if not min_wait <= wait <= max_wait:
                    continue
            path = legs + [flight]
            cost = price + flight["price"]
            if target == destination:
                yield {"price": cost, "flights": path}
            elif len(path) < 3:
                yield from walk(target, visited | {target}, path, cost, flight["arrive_at"])

    return nsmallest(20, walk(origin, {origin}, [], 0), key=lambda route: route["price"])
