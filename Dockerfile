# ---------- Стадия 1: сборка зависимостей ----------
FROM python:3.11-slim AS builder

WORKDIR /app

# сначала только requirements — чтобы кэш работал при изменении кода
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ---------- Стадия 2: рантайм ----------
FROM python:3.11-slim

WORKDIR /app

# копируем установленные зависимости из builder
COPY --from=builder /install /usr/local

# и только потом код приложения
COPY . .

EXPOSE 8000

# точка входа — gunicorn
CMD ["gunicorn", "-b", "0.0.0.0:8000", "-w", "1", "app:app"]
