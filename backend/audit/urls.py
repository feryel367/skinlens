from django.urls import path

from audit.views import JournalView

urlpatterns = [path('journal/', JournalView.as_view())]
