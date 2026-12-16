from django.contrib import admin

from automatisation.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Lecture seule : c'est le journal des messages envoyés par n8n."""

    list_display = ['envoyee_le', 'type', 'sujet', 'cle']
    list_filter = ['type']
    search_fields = ['cle', 'sujet']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
