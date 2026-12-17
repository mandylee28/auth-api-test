# Mock Auth Service — container image.
#
# Only the runtime dependencies go into the image (fastapi + uvicorn);
# the test tools in requirements.txt stay outside, so the image stays
# small and contains just the service.
#
# Build:  docker build -t auth-api-test .
# Run:    docker run --rm -p 8000:8000 auth-api-test
# Then open http://127.0.0.1:8000/docs

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir "fastapi>=0.110" "uvicorn>=0.29"

COPY app ./app
COPY locales ./locales

# The SQLite database lives in /tmp so the service can run as a
# non-root user without needing write access to /app.
ENV AUTH_DB_PATH=/tmp/auth.db

RUN useradd appuser
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --retries=6 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
