FROM python:3.12.8-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY migrations ./migrations
# Sin privilegios de root dentro del contenedor.
RUN useradd --create-home --uid 1000 rates
USER rates
CMD ["python", "-m", "rates_api", "serve"]
