from django.contrib import admin

from messagerie.models import Conversation, Message, Notification


class MessagesEnLigne(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ['auteur', 'texte', 'envoye_le', 'lu_le']
    can_delete = False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """Lecture seule : un échange médical ne se réécrit pas."""

    list_display = ['analyse', 'praticien', 'cree_le']
    readonly_fields = ['analyse', 'praticien', 'cree_le']
    inlines = [MessagesEnLigne]

    def has_add_permission(self, request):
        return False


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['cree_le', 'destinataire', 'sujet', 'titre', 'lue_le']
    list_filter = ['sujet']
    readonly_fields = ['destinataire', 'sujet', 'titre', 'texte', 'lien', 'cree_le', 'lue_le']

    def has_add_permission(self, request):
        return False
