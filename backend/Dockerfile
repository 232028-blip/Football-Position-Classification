FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY football_position_classification.py utils.py ./
COPY backend/app.py backend/forecast.py backend/train_forecast.py ./backend/
RUN mkdir -p data output backend/models
EXPOSE 5000
CMD ["python", "backend/app.py"]
