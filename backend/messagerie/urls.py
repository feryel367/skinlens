from django.urls import path

from messagerie.views import (
    ConversationsView,
    ConversationView,
    LectureView,
    NotificationsLuesView,
    NotificationsView,
)

urlpatterns = [
    path('analyses/<uuid:pk>/conversation/', ConversationView.as_view()),
    path('analyses/<uuid:pk>/conversation/lu/', LectureView.as_view()),
    path('conversations/', ConversationsView.as_view()),
    path('notifications/', NotificationsView.as_view()),
    path('notifications/lues/', NotificationsLuesView.as_view()),
]
