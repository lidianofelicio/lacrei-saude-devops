FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app
RUN python -m venv /opt/venv
COPY requirements.txt requirements-server.txt ./
RUN python -m pip install --no-cache-dir -r requirements-server.txt && python -m pip check

COPY manage.py ./
COPY api/ ./api/

USER 1000:1000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]

CMD ["gunicorn", "api.wsgi:application", "--no-control-socket", \
     "--worker-class", "gthread", "--workers", "1", "--threads", "2", \
     "--bind", "0.0.0.0:8000", "--access-logfile", "-", \
     "--access-logformat", "%(m)s %(s)s %(L)s", "--error-logfile", "-"]
