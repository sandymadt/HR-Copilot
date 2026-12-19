FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend:/app/mcp-server

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY mcp-server/requirements.txt ./mcp-requirements.txt
RUN pip install --no-cache-dir -r mcp-requirements.txt

COPY backend ./backend
COPY mcp-server ./mcp-server

WORKDIR /app/mcp-server

CMD ["python", "server.py"]
