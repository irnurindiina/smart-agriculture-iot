FROM python:3.13-slim

WORKDIR /srv
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY simulator.py .

RUN useradd --create-home appuser
USER appuser

CMD ["python", "simulator.py"]
