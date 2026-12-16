FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=120 --retries 10 -r requirements.txt

COPY app.py moteur.py ./
COPY modeles/efficientnet-b0-v2 modeles/efficientnet-b0-v2
RUN useradd --uid 1000 skinlens
USER skinlens
ENV MODELE_DEFAUT=efficientnet-b0-v2
EXPOSE 8001
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8001"]
