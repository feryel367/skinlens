FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=120 --retries 10 -r requirements.txt

COPY . .
RUN DJANGO_SECRET_KEY=build DJANGO_DEBUG=False DJANGO_ALLOWED_HOSTS=localhost \
    DATABASE_URL=sqlite:////tmp/build.db CLERK_ISSUER=https://build \
    CLERK_SECRET_KEY=build CLERK_AUTHORIZED_PARTIES=build \
    python manage.py collectstatic --noinput \
 && useradd --uid 1000 --create-home skinlens && mkdir -p media && chown skinlens media

USER skinlens
EXPOSE 8000
CMD ["daphne", "--bind", "0.0.0.0", "--port", "8000", "config.asgi:application"]
