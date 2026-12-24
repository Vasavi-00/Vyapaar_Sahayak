import logging

from django.db import connection
from django.http import JsonResponse

logger = logging.getLogger(__name__)


def health_check(request):
    db_status = "ok"
    http_status = 200

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("Health check database connectivity error.")
        db_status = "unavailable"
        http_status = 503

    return JsonResponse(
        {
            "status": "success" if http_status == 200 else "degraded",
            "message": (
                "Vyapaar Sahayak backend is running!"
                if http_status == 200
                else "Backend is running, but the database is unavailable."
            ),
            "application": "Vyapaar Sahayak",
            "database": db_status,
        },
        status=http_status,
    )
