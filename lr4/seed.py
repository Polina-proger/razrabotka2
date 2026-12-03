import os
from datetime import timedelta

import psycopg

from flights import DAYS, FIRST_DAY, generate_flights


def seed():
    with psycopg.connect(os.environ["PG_DSN"]) as conn, conn.cursor() as cursor:
        # Заменяем учебное расписание одной транзакцией без дубликатов.
        cursor.execute("TRUNCATE flights")
        with cursor.copy("COPY flights FROM STDIN") as stream:
            for offset in range(DAYS):
                day = FIRST_DAY + timedelta(days=offset)
                for flight in generate_flights(day, "LOCAL", 1500):
                    stream.write_row(flight)
        cursor.execute("ANALYZE flights")
    print(f"Загружено {DAYS * 1500} рейсов за {DAYS} дней с {FIRST_DAY}")


if __name__ == "__main__":
    seed()
