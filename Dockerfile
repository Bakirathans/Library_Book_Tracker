FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies first to improve Docker layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# SQLite database is stored here; mount a volume at runtime to preserve it.
RUN mkdir -p /app/data
VOLUME ["/app/data"]

EXPOSE 5000

CMD ["python", "app.py"]    
