FROM python:3.13-slim

WORKDIR /srv
ENV PYTHONUNBUFFERED=1

# Copy requirements first: Docker reuses this layer until the file changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Run as a normal user, not root. /data holds the SQLite file (a volume).
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=4s --retries=10 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=3)"]

CMD ["python", "-m", "app.main"]
