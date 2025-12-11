FROM python:3.12-slim

# Install system dependencies for MySQL
RUN apt-get update && apt-get install -y \
    default-libmysqlclient-dev \
    build-essential \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY zoho_sync /app/

# Expose port
EXPOSE 8000

# Default command (can be overridden in compose)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
