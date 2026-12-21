FROM python:3.11-slim

WORKDIR /app

# Install Chromium, FFmpeg, unified Arabic+Latin DejaVu + Noto fonts, and runtime deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    chromium \
    fonts-dejavu-core \
    fonts-freefont-ttf \
    fonts-noto-core \
    fonts-liberation \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /app/outputs /app/outputs/_cache && chmod -R a+rwX /app

# Hugging Face Spaces uses port 7860 by default; Render/Railway override $PORT automatically
ENV PORT=7860
ENV PYTHONUNBUFFERED=1
EXPOSE 7860

# Single worker with 4 threads keeps the in-memory async job progress queue consistent
CMD ["sh", "-c", "gunicorn -b 0.0.0.0:${PORT:-7860} --timeout 240 --workers 1 --threads 4 app:app"]
