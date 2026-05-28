FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt requirements-bot.txt ./
RUN pip install --no-cache-dir -r requirements-bot.txt

COPY lootbot ./lootbot
COPY config.json ./config.json

# Always-on bot (JobQueue polling + admin filter commands).
CMD ["python", "-m", "lootbot.app"]
