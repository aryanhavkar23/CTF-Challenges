# Use official lightweight Python image
FROM python:3.11-slim

# Prevent Python from writing bytecode and enable unbuffered terminal logging
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_DEBUG=0

# Set container working directory
WORKDIR /app

# Create non-root user and group for safe execution
RUN useradd -m -u 1000 -s /bin/bash ctfuser

# Install application dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application package and entrypoint
COPY empty-dashboard/app/ ./app/
COPY empty-dashboard/run.py .

# Prepare directories for runtime database and logs, and set non-root ownership
RUN mkdir -p /app/data /app/logs && \
    chown -R ctfuser:ctfuser /app

# Switch to non-root user
USER ctfuser

# Expose standard challenge port
EXPOSE 5000

# Start production-style WSGI server (Gunicorn) with dynamic PORT support
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 1 --threads 4 run:app"]
