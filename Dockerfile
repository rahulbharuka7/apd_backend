FROM python:3.11-slim

# Prevent Python from writing pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Set working directory
WORKDIR /app

# System deps (build essentials for some libs like bcrypt, psycopg2, pandas)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir fastapi uvicorn[standard] psycopg2-binary

# Copy project
COPY . .

# Expose the app port
EXPOSE 8000

# Default environment variables (can be overridden by Docker/compose)
ENV HOST=0.0.0.0 \
    PORT=8000 \
    MODULE_NAME=app.main \
    VARIABLE_NAME=app

# Start the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]


