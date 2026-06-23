FROM python:3.11-slim

WORKDIR /app

# System deps needed by some async drivers / SSL
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY bot/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY shared ./shared
COPY bot ./bot

WORKDIR /app/bot

# The bot's internal API listens on this port for the dashboard to call.
# Koyeb's health check can point at /internal/health on this port.
EXPOSE 8081

CMD ["python", "bot.py"]
