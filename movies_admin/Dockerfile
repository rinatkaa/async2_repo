
FROM python:3.12-slim

RUN apt-get update && apt-get install -y \
    gettext\
    build-essential \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/app

# Запрещает Python записывать файлы pyc на диск (эквивалент опции python -B)
ENV PYTHONDONTWRITEBYTECODE=1

#Запрещает Python буферизовать stdout и stderr (эквивалент опции python -u)
ENV PYTHONUNBUFFERED=1

COPY requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# так как указан WORKDIR , то копированеи пройдет в WORKDIR
COPY . .

RUN python manage.py compilemessages -l en -l ru

RUN mkdir -p /app/static /app/media && \
    chmod 755 /app/static /app/media

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]

#CMD ["uwsgi", "--ini", "./uwsgi/uwsgi.ini"]
CMD USWGI_PORT=${DJANGO_PORT:-8000} uwsgi --ini ./uwsgi/uwsgi.ini
#EXPOSE 8000
#CMD ["python3", "manage.py", "runserver", "0.0.0.0:8000"]
