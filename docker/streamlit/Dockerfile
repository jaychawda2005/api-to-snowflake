FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY streamlit/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Streamlit config (disable telemetry)
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# Note: Volumes are mapped in docker-compose for live reloading,
# but we copy the app here so the image works standalone.
COPY streamlit/ /app/

EXPOSE 8501

ENTRYPOINT ["streamlit", "run", "app.py"]
