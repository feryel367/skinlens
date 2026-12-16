from django.urls import path

from accounts.views import (
    CompteDetailView,
    ComptesView,
    ConnexionView,
    DeconnexionView,
    InscriptionView,
    MoiView,
    RafraichirView,
)

urlpatterns = [
    path('moi/', MoiView.as_view()),
    path('comptes/', ComptesView.as_view()),
    path('comptes/<uuid:pk>/', CompteDetailView.as_view()),
    path('auth/inscription/', InscriptionView.as_view()),
    path('auth/connexion/', ConnexionView.as_view()),
    path('auth/rafraichir/', RafraichirView.as_view()),
    path('auth/deconnexion/', DeconnexionView.as_view()),
]
