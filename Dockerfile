# Multi-stage build for Railway deployment
FROM python:3.11-slim as backend-builder

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Node.js stage for frontend
FROM node:20-alpine as frontend-builder

WORKDIR /app/frontend

# Copy frontend files
COPY frontend/package.json frontend/yarn.lock ./
RUN yarn install --frozen-lockfile --legacy-peer-deps

COPY frontend/ ./
RUN yarn build

# Final stage
FROM python:3.11-slim

WORKDIR /app

# Install supervisor and system dependencies
RUN apt-get update && apt-get install -y \
    supervisor \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python dependencies from builder
COPY --from=backend-builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=backend-builder /usr/local/bin /usr/local/bin

# Copy backend code
COPY backend/ /app/backend/

# Copy frontend build
COPY --from=frontend-builder /app/frontend/build /app/frontend/build

# Copy supervisor config
COPY supervisord.conf /app/supervisord.conf

# Create log directory
RUN mkdir -p /var/log/supervisor

# Expose port (Railway uses PORT env variable)
EXPOSE 8000
ENV PORT=8000

# Start supervisor
CMD ["sh", "-c", "echo 'Starting supervisord...' && supervisord -n -c /app/supervisord.conf"]
