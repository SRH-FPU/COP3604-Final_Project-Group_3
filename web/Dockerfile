FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir flask==3.1.0 gunicorn==23.0.0 prometheus-flask-exporter==0.23.2

COPY web/ /app/web/
COPY ai/rag.py /app/ai/rag.py

WORKDIR /app/web

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "240", "app:app"]


