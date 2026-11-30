# Pulse v5.8 — tek imaj, iki servis (arayüz + 7/24 worker). Kullanım: deploy/docker-compose.yml
FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PULSE_SHARED=1 PULSE_DATA_DIR=/data
COPY requirements.txt .
RUN pip install -r requirements.txt
# İsteğe bağlı: Interactive Brokers köprüsü için  →  RUN pip install ib_async
COPY . .
VOLUME ["/data"]
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
