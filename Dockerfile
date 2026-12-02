FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RELAY_DATA_DIR=/tmp/civic-relay
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && groupadd --gid 10001 relay && useradd --no-create-home --uid 10001 --gid 10001 relay
COPY --chown=10001:10001 civicrelay/ civicrelay/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health/ready', timeout=2).read()"
CMD ["python", "-m", "civicrelay", "serve", "--host", "0.0.0.0", "--port", "8000"]
