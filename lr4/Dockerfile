FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home app
COPY *.py ./
USER app
CMD ["uvicorn", "search_sync:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
