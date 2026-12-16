from django.urls import path

from automatisation.views import AFaireView, AffectationView, AnalyseView, ReservationView

urlpatterns = [
    path('automatisation/a-faire/', AFaireView.as_view()),
    path('automatisation/a-faire/<str:type_>/', AFaireView.as_view()),
    path('automatisation/notifications/', ReservationView.as_view()),
    path('automatisation/analyses/<uuid:pk>/analyser/', AnalyseView.as_view()),
    path('automatisation/analyses/<uuid:pk>/affecter/', AffectationView.as_view()),
]
