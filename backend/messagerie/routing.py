from django.urls import path

from messagerie.consumers import TempsReel

websocket_urlpatterns = [path('ws/', TempsReel.as_asgi())]
