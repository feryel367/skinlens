from django.contrib import admin

from audit.models import Trace


@admin.register(Trace)
class TraceAdmin(admin.ModelAdmin):
    """Lecture seule : ni ajout, ni modification, ni suppression."""

    list_display = ['le', 'utilisateur', 'action', 'analyse']
    list_filter = ['action']
    search_fields = ['utilisateur__email', 'analyse']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
