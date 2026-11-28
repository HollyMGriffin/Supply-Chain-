FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/app/data/supply_chain.db

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY *.py schema.sql ./
COPY db/ db/
COPY routes/ routes/
COPY static/ static/
COPY templates/ templates/

RUN groupadd --system supplychain \
    && useradd --system --gid supplychain supplychain \
    && install -d -o supplychain -g supplychain /app/data
USER supplychain

EXPOSE 8000
CMD ["python", "-m", "flask", "--app", "app", "run", "--host", "0.0.0.0", "--port", "8000"]
