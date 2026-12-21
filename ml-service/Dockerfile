FROM python:3.12-slim-bookworm AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app.py backend/schema.py backend/forecast.py ./backend/
RUN chmod 0755 /app/backend && chmod 0644 /app/backend/*.py
FROM base AS training
COPY football_position_classification.py utils.py ./
COPY backend/build_forecast.py backend/train_forecast.py ./backend/
COPY --from=dataset FIFA_Male_Players_2015_2023.csv ./data/
RUN mkdir -p output backend/models && python football_position_classification.py --experiment baseline && python -m backend.build_forecast
FROM base
COPY --from=training /app/backend/models/ ./backend/models/
USER 65534
CMD ["gunicorn","--bind=0.0.0.0:5000","--timeout=90","backend.app:app"]
