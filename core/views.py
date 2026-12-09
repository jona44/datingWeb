from django.conf import settings
from django.db import Error as DatabaseError
from django.db import connection, transaction
from django.http import Http404, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods


@require_http_methods(['GET', 'HEAD'])
def assetlinks(request):
    """Serve Android Digital Asset Links JSON for the resolved app variant."""
    variant = getattr(request, 'app_variant', None)
    entries = getattr(settings, 'ANDROID_ASSETLINKS_BY_VARIANT', {}).get(variant)
    if not entries:
        raise Http404('Digital Asset Links not configured for this domain.')
    return JsonResponse(entries, safe=False, json_dumps_params={'indent': 2})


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
