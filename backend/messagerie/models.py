from django.conf import settings
from django.db import models

from analyses.models import Analyse


class Conversation(models.Model):
    """Échange entre le patient et son praticien, à propos d'une analyse précise."""

    analyse = models.OneToOneField(Analyse, on_delete=models.CASCADE, related_name='conversation')
    # Le praticien affecté à l'analyse, sinon le premier qui répond.
    praticien = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conversations',
    )
    cree_le = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Conversation sur {self.analyse_id}'


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name='messages'
    )
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    texte = models.TextField(max_length=2000)
    envoye_le = models.DateTimeField(auto_now_add=True)
    lu_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['envoye_le']
        indexes = [models.Index(fields=['conversation', 'envoye_le'])]

    def __str__(self):
        return f'{self.auteur} · {self.envoye_le:%d/%m %H:%M}'


class Sujet(models.TextChoices):
    MESSAGE = 'message', 'Nouveau message'
    AVIS = 'avis', 'Avis disponible'
    AFFECTATION = 'affectation', 'Analyse confiée'


class Notification(models.Model):
    """Ce qui s'affiche sous la cloche : en direct si la personne est connectée, sinon après."""

    destinataire = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications'
    )
    sujet = models.CharField(max_length=15, choices=Sujet.choices)
    titre = models.CharField(max_length=120)
    texte = models.CharField(max_length=300, blank=True)
    lien = models.CharField(max_length=200)
    cree_le = models.DateTimeField(auto_now_add=True)
    lue_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-cree_le']
        indexes = [models.Index(fields=['destinataire', 'lue_le'])]

    def __str__(self):
        return f'{self.destinataire} · {self.titre}'
