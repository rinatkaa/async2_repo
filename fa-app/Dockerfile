FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt requirements.txt

RUN  apt-get update \
     && apt-get install -y --no-install-recommends \
          netcat-openbsd \
          curl \
     && apt-get install -y --no-install-recommends vim \
     && pip install --upgrade pip \
     && pip install -r requirements.txt \
     &&  apt-get clean && rm -rf /var/lib/apt/lists/*

COPY . .

CMD uvicorn main:app --host 0.0.0.0 --port ${FAPP_PORT:-8001} --workers 1
#CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "${FAPP_PORT}", "--workers", "1"]
#CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
