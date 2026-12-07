from django.db import Error as DatabaseError
from django.db import connection, transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods


@require_http_methods(['GET', 'HEAD'])
@never_cache
def healthz(request):
    """
    Read-only health check endpoint verifying Django responsiveness and
    database connectivity without exposing credentials or internal errors.
    """
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                if connection.vendor == 'postgresql':
                    cursor.execute('SET LOCAL statement_timeout = 2000')
                cursor.execute('SELECT 1')
                cursor.fetchone()
    except DatabaseError:
        return JsonResponse(
            {'status': 'unhealthy', 'database': 'unavailable'},
            status=503,
        )

    return JsonResponse(
        {'status': 'healthy', 'database': 'connected'},
        status=200,
    )
