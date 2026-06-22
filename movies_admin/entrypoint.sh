#!/bin/bash
set -e

echo "Applying database migrations..."
# приходиться таким заниматься потому что в дампе БД уже вшита первая миграция.
# которая игнорирует наличие других моделей.
python manage.py migrate movies 0001 --fake --noinput
# теперь спокойно создаем остальные.
python manage.py migrate movies --noinput || echo "модели уже импортированы"
# запасной вариант:
#echo "CREATE TABLE movies_statemodel"
#python manage.py dbshell -- -c 'CREATE TABLE "movies_statemodel" ("id" smallint NOT NULL PRIMARY KEY CHECK ("id" >= 0), "last_film_id" uuid NULL, "started_at" timestamp with time zone NULL, "finished_at" timestamp with time zone NULL, "status" boolean NOT NULL, "failed_ids" jsonb NULL);'


echo "Collecting static files..."
python manage.py collectstatic --noinput --clear  # --clear очищает старую статику

python manage.py createsuperuser --noinput || echo "Superuser already exists"

python manage.py upload_to_elastic

echo "Starting server..."
exec "$@"