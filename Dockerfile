# Use Python 3.9 slim image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies including nmap for network discovery
RUN apt-get update && apt-get install -y \
    gcc \
    ca-certificates \
    curl \
    nmap \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies with SSL flexibility
# This handles corporate proxies like Zscaler
ARG PIP_TRUSTED_HOST=""
ARG PIP_INDEX_URL=""
RUN if [ -n "$PIP_TRUSTED_HOST" ]; then \
        TRUSTED_HOST_FLAGS=""; \
        for host in $PIP_TRUSTED_HOST; do \
            TRUSTED_HOST_FLAGS="$TRUSTED_HOST_FLAGS --trusted-host $host"; \
        done; \ 
        pip install --no-cache-dir $TRUSTED_HOST_FLAGS -r requirements.txt; \
    elif [ -n "$PIP_INDEX_URL" ]; then \
        pip install --no-cache-dir --index-url $PIP_INDEX_URL -r requirements.txt; \
    else \
        pip install --no-cache-dir -r requirements.txt || \
        pip install --no-cache-dir --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org -r requirements.txt; \
    fi

# Copy application code
COPY . .

# Create non-root user first
RUN adduser --disabled-password --gecos '' appuser

# Create necessary directories with proper ownership
RUN mkdir -p uploads data && \
    chown -R appuser:appuser /app

USER appuser

# Set environment variables
ENV FLASK_APP=run.py
ENV FLASK_ENV=production
ENV PYTHONPATH=/app

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

# Run the application
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "run:app"]