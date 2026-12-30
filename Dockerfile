# ---- Build stage (slim image, no extras) ----
    FROM python:3.12-slim AS base

    # Don't buffer Python output — you'll see logs instantly in Docker
    ENV PYTHONUNBUFFERED=1
    
    WORKDIR /app
    
    # Install dependencies first (this layer gets cached if requirements.txt
    # hasn't changed, so rebuilds are fast)
    COPY requirements.txt .
    RUN pip install --no-cache-dir -r requirements.txt
    
    # Copy the application code
    COPY app/ ./app/
    
    # Expose the port uvicorn will listen on
    EXPOSE 8000
    
    # Run the FastAPI app with uvicorn
    # --host 0.0.0.0  = listen on all interfaces (required inside a container)
    # --port 8000     = the port we exposed above
    CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]