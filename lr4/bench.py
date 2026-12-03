import argparse
import asyncio
from dataclasses import dataclass
from datetime import timedelta
from math import ceil
from random import Random
from time import perf_counter

import httpx

from flights import AIRPORTS, DAYS, FIRST_DAY


@dataclass
class Sample:
    start: float
    end: float
    error: bool


async def hit(client, path, samples, timeout, params=None):
    start = perf_counter()
    try:
        async with asyncio.timeout(timeout):
            response = await client.get(path, params=params)
        error = response.is_error
    except (TimeoutError, httpx.HTTPError):
        error = True
    samples.append(Sample(start, perf_counter(), error))


async def closed_loop(send, stop):
    while perf_counter() < stop:
        await send()


async def open_loop(send, stop, interval):
    planned = perf_counter() + interval()
    waiting = set()
    while planned < stop:
        await asyncio.sleep(max(0, planned - perf_counter()))
        if perf_counter() >= stop:
            break
        task = asyncio.create_task(send())
        waiting.add(task)
        task.add_done_callback(waiting.discard)
        planned += interval()
    await asyncio.gather(*waiting)


def summarize(samples, start, stop):
    measured = [s for s in samples if start <= s.start < stop]
    times = sorted((s.end - s.start) * 1000 for s in measured)
    completed = sum(start <= s.end < stop for s in samples)

    def percentile(p):
        return f"{times[ceil(p * len(times)) - 1]:.1f}" if times else "—"

    errors = f"{100 * sum(s.error for s in measured) / len(measured):.1f}" if measured else "—"
    maximum = f"{times[-1]:.1f}" if times else "—"
    return (len(measured), f"{completed / (stop - start):.2f}", percentile(.50),
            percentile(.95), percentile(.99), maximum, errors)


async def measure(args):
    rng, arrival = Random(42), Random(2026)
    search_samples, health_samples = [], []
    limits = httpx.Limits(max_connections=None, max_keepalive_connections=100)
    options = dict(base_url="http://127.0.0.1:8000", limits=limits, timeout=None, trust_env=False)
    async with httpx.AsyncClient(**options) as search_client, httpx.AsyncClient(**options) as health_client:
        start = perf_counter() + args.warmup
        stop = start + args.seconds

        async def search():
            origin, destination = rng.sample(AIRPORTS, 2)
            day = FIRST_DAY + timedelta(days=rng.randrange(DAYS))
            params = {"origin": origin, "destination": destination, "date": day.isoformat()}
            await hit(search_client, "/search", search_samples, args.timeout, params)

        async def health():
            await hit(health_client, "/health", health_samples, args.timeout)

        if args.closed:
            load = asyncio.gather(*(closed_loop(search, stop) for _ in range(args.closed)))
        else:
            load = open_loop(search, stop, lambda: arrival.expovariate(args.rate))
        await asyncio.gather(load, open_loop(health, stop, lambda: 0.1))

    mode = f"C={args.closed}" if args.closed else f"открытый, λ={args.rate:g}"
    print(f"{mode} | замер {args.seconds:g} с | прогрев {args.warmup:g} с | тайм-аут {args.timeout:g} с")
    print(f"{'Маршрут':<9} {'N':>5} {'req/s':>7} {'p50':>8} {'p95':>8} {'p99':>8} {'max':>8} {'err %':>7}")
    for path, samples in (("/search", search_samples), ("/health", health_samples)):
        values = summarize(samples, start, stop)
        print(f"{path:<9} {values[0]:>5} {values[1]:>7} " + " ".join(f"{v:>8}" for v in values[2:]))
    print("p50, p95, p99 и max — мс")


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--closed", type=int)
    mode.add_argument("--rate", type=float)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--warmup", type=float, default=10)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    if ((args.closed is not None and args.closed <= 0) or (args.rate is not None and args.rate <= 0)
            or args.seconds <= 0 or args.warmup < 0 or args.timeout <= 0):
        parser.error("Нагрузка, длительность и тайм-аут должны быть положительными, прогрев — неотрицательным")
    asyncio.run(measure(args))


if __name__ == "__main__":
    main()
