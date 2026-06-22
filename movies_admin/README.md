## как запустить 
load_dotenv должен быть в settings.py
.env лежать в корне проекта
DJANGO_SETTINGS_MODULE=config.settings

```shell
python manage.py collectstatic
```

```
 uwsgi --ini ./uwsgi/uwsgi.ini
```

gunicorn не обслуживает статику. 
```shell
PORT=8003 gunicorn config.wsgi:application
или так
DJANGO_SETTINGS_MODULE=config.settings  PORT=8003 gunicorn config.wsgi:application
```
PORT - переменная gunicorn



Проверьте, что файлы действительно есть в томе:

bash
# Проверяем в контейнере django
docker compose exec django ls -la /app/static/

# Проверяем в контейнере nginx
docker compose exec nginx ls -la /app/static/


Том static_volume один и тот же, но в разных контейнерах он смонтирован в разные директории:
В django: /app/static
В nginx: /app/static
Нужно, чтобы пути совпадали. Есть два варианта:

```python
def health(request):
    # Хорошо: просто говорим, что процесс жив
    return HttpResponse("OK")
```

Docker будет стучаться на ваш /health вечно, каждые 30 секунд, пока контейнер жив. Это фича, а не баг. Если ваш сервис перестанет отвечать через час после запуска, Docker это заметит через 30 секунд и пометит контейнер как unhealthy.

```python
_start_time = time.time()

def health_check(request):
    return HttpResponse(f"OK since {int(time.time() - _start_time)}s", content_type="text/plain")
```

```python

if settings.DEBUG:  # ← только когда DEBUG=True
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
В разработке (DEBUG=True):

Django сервер сам отдает статику

Удобно для локальной разработки
```