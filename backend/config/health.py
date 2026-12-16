import redis
from django.conf import settings
from django.db import Error, connection
from django.http import JsonResponse
from django.views.decorators.http import require_safe


def etat_temps_reel():
    """Redis répond-il ? Sans lui, l'application marche, mais plus rien n'est en direct."""
    if not settings.REDIS_URL:
        return 'memoire'
    try:
        client = redis.Redis.from_url(
            settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1
        )
        with client:
            client.ping()
    except redis.RedisError:
        return 'degrade'
    return 'ok'


@require_safe  # GET et HEAD seulement (constat SonarQube S3752)
def health(request):
    """API en vie et base joignable. Redis en panne ne fait pas échouer la sonde."""
    try:
        with connection.cursor() as curseur:
            curseur.execute('SELECT 1')
    except Error:
        return JsonResponse({'status': 'indisponible'}, status=503)
    return JsonResponse({'status': 'ok', 'temps_reel': etat_temps_reel()})
