FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system --gid 10001 newshub \
    && useradd --system --uid 10001 --gid newshub newshub \
    && install -d -o newshub -g newshub /app/data
COPY --chown=newshub:newshub news_hub ./news_hub
COPY --chown=newshub:newshub config ./config
USER newshub

EXPOSE 3000
CMD ["gunicorn", "--bind", "0.0.0.0:3000", "--no-control-socket", "--preload", "--threads", "4", "news_hub.web:app"]
