FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home dataguard && mkdir data && chown dataguard data
COPY app/ app/
COPY scripts/ scripts/
COPY start.sh .
USER dataguard
EXPOSE 8001
CMD ["sh", "start.sh"]
