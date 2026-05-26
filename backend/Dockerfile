# Use lightweight official Python runtime as base
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080

# Set working directory
WORKDIR /app

# Install system dependencies if any are needed (e.g. git or curl)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source code and package scripts
COPY backend/ ./backend/

# Expose port
EXPOSE 8080

# Command to launch the FastAPI server using Uvicorn
CMD exec uvicorn backend.main:app --host 0.0.0.0 --port $PORT
