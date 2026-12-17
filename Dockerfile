# Matches pinned playwright==1.49.1 cleanly with Chromium & Linux OS libraries baked in.
FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install Python runtime dependencies first for better Docker layer caching.
COPY requirements.txt pyproject.toml README.md ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy source package, config, and clean default expected-prices template.
COPY src/ ./src/
COPY config/ ./config/
COPY data/input/ ./data/input/

RUN pip install --no-cache-dir --no-deps -e . \
    && mkdir -p data/output logs screenshots

ENTRYPOINT ["python", "-m", "stock_market_automation.main"]
CMD ["--scenario", "all", "--headless", "--aws-sync", "--sns-alerts"]
