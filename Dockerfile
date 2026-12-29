FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Deno (JS runtime required for yt-dlp YouTube extraction)
RUN curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -U -r requirements.txt

COPY app ./app
RUN useradd -m -u 1000 botuser \
    && mkdir -p /tmp/jobs /app/cookies \
    && chown -R botuser:botuser /app /tmp/jobs

USER botuser
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]