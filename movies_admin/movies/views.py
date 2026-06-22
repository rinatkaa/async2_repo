from django.shortcuts import render
import sys
import platform
from datetime import datetime
from django.http import JsonResponse
from django.core.cache import cache
from django.conf import settings
import time
from datetime import datetime
from django.db import connections, OperationalError


def health_check(request):
    """
    Подробный health check endpoint
    """
    health_data = {
        'status': 'healthy',
        'version': getattr(settings, 'APP_VERSION', '1.0.0'),
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'checks': {}
    }

    http_status = 200

    # Проверка базы данных
    db_status = check_database()
    health_data['checks']['database'] = db_status
    if db_status.get('status') != 'ok':
        health_data['status'] = 'unhealthy'
        http_status = 503

    # Проверка дискового пространства (для медиа/статики)
    disk_status = check_disk_space()
    health_data['checks']['disk'] = disk_status
    if disk_status.get('status') != 'ok' and http_status == 200:
        http_status = 503

    # Информация о системе
    health_data['system'] = {
        'python_version': sys.version,
        'platform': platform.platform()
    }

    return JsonResponse(health_data, status=http_status)


def check_database():
    """Проверка соединения с БД"""
    try:
        with connections['default'].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.execute("SELECT version()")
            version = cursor.fetchone()[0][:50]  # Обрезаем длинную версию
        return {
            'status': 'ok',
            'message': 'Database connection successful',
            'version': version
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': str(e)
        }


def check_disk_space():
    """Проверка свободного места на диске"""
    import shutil

    try:
        # Проверяем место в директории медиа/статики
        statvfs = shutil.disk_usage('./')
        free_percent = (statvfs.free / statvfs.total) * 100

        if free_percent < 10:
            return {
                'status': 'warning',
                'message': f'Low disk space: {free_percent:.1f}% free',
                'free_gb': statvfs.free / (1024 ** 3),
                'total_gb': statvfs.total / (1024 ** 3)
            }

        return {
            'status': 'ok',
            'free_gb': round(statvfs.free / (1024 ** 3), 2),
            'total_gb': round(statvfs.total / (1024 ** 3), 2),
            'free_percent': round(free_percent, 1)
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': str(e)
        }


def health_check2(request):
    status = 'ok'
    checks = {}

    # Проверяем БД, но не падаем при ошибке
    try:
        with connections['default'].cursor() as cursor:
            cursor.execute("SELECT 1")
        checks['database'] = 'ok'
    except Exception as e:
        checks['database'] = f'error: {str(e)[:50]}'
        status = 'degraded'  # Не unhealthy, а degraded

    return JsonResponse({
        'status': status,
        'checks': checks,
        'timestamp': time.time()
    })


def health_check3(request):
    """
    Health check endpoint с повторными попытками подключения к БД
    """
    health_data = {
        'status': 'ok',
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'checks': {}
    }
    http_status = 200

    # Проверка базы данных с retry
    db_status = check_database_with_retry(max_retries=3, delay=1)
    health_data['checks']['database'] = db_status

    if db_status.get('status') != 'ok':
        health_data['status'] = 'unhealthy'
        http_status = 503
        # Не проверяем остальное, если БД недоступна
        return JsonResponse(health_data, status=http_status)

    # Проверка статических файлов (опционально)
    static_status = check_static_files()
    health_data['checks']['static'] = static_status

    return JsonResponse(health_data, status=http_status)


def check_database_with_retry(max_retries=3, delay=1):
    """Проверка БД с повторными попытками"""
    for attempt in range(max_retries):
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.execute("SELECT version()")
                version = cursor.fetchone()[0][:50]
            return {
                'status': 'ok',
                'message': 'Database connection successful',
                'version': version
            }
        except OperationalError as e:
            if attempt < max_retries - 1:
                time.sleep(delay)
                continue
            return {
                'status': 'error',
                'message': f'Database connection failed after {max_retries} attempts: {str(e)}'
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }


def check_static_files():
    """Проверка наличия статических файлов"""
    import os
    from django.conf import settings

    static_root = getattr(settings, 'STATIC_ROOT', None)
    if not static_root:
        return {'status': 'warning', 'message': 'STATIC_ROOT not configured'}

    if not os.path.exists(static_root):
        return {'status': 'warning', 'message': f'Static directory {static_root} does not exist'}

    # Проверяем, есть ли хотя бы один статический файл
    files = [f for f in os.listdir(static_root) if os.path.isfile(os.path.join(static_root, f))]
    if not files:
        return {'status': 'warning', 'message': 'No static files found'}

    return {'status': 'ok', 'message': f'{len(files)} static files found'}
