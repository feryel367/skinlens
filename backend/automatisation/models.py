from django.db import models


class TypeNotification(models.TextChoices):
    NOUVELLE_ANALYSE = 'nouvelle_analyse', 'Nouvelle analyse à examiner'
    AVIS_DISPONIBLE = 'avis_disponible', 'Avis disponible pour le patient'
    BLOQUEE = 'bloquee', 'Analyse bloquée (modèle injoignable)'
    RAPPEL_24H = 'rappel_24h', "Rappel : pas d'avis depuis 24 h"
    ESCALADE_48H = 'escalade_48h', "Escalade : pas d'avis depuis 48 h"
    NON_LUE_3J = 'non_lue_3j', 'Relance : avis non lu depuis 3 jours'
    SUIVI_30J = 'suivi_30j', 'Rappel de suivi : pas de photo depuis 30 jours'
    FILE_DU_JOUR = 'file_du_jour', 'File de revue du jour'
    RAPPORT_HEBDO = 'rapport_hebdo', 'Rapport hebdomadaire'
    REFUS_IMAGE = 'refus_image', 'Image refusée (hors domaine)'
    REAFFECTATION = 'reaffectation', "Réaffectation par l'administrateur"
    BIENVENUE = 'bienvenue', 'Bienvenue à un nouveau praticien'
    MESSAGE_NON_LU = 'message_non_lu', 'Message non lu depuis 15 min'


class Notification(models.Model):
    """E-mail envoyé par n8n, réservé avant l'envoi pour ne jamais partir deux fois."""

    type = models.CharField(max_length=20, choices=TypeNotification.choices)
    cle = models.CharField(max_length=120)
    destinataires = models.JSONField(default=list)
    sujet = models.CharField(max_length=200)
    envoyee_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-envoyee_le']
        constraints = [
            models.UniqueConstraint(fields=['type', 'cle'], name='une_notification_par_objet')
        ]

    def __str__(self):
        return f'{self.get_type_display()} · {self.cle}'
