from django.conf import settings
from django.db import models


class Action(models.TextChoices):
    SOUMISSION = 'soumission', 'Soumission'
    CONSULTATION = 'consultation', "Consultation de l'image"
    VALIDATION = 'validation', 'Validation'
    LECTURE = 'lecture', 'Lecture du résultat'
    EXPORT = 'export', 'Export PDF'
    SUPPRESSION = 'suppression', 'Suppression'
    MESSAGE = 'message', 'Message'


class TraceModifiee(Exception):
    pass


class Trace(models.Model):
    """RM5 : qui a fait quoi, sur quelle analyse, quand (un UUID : la trace survit à l'analyse)."""

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+'
    )
    action = models.CharField(max_length=15, choices=Action.choices)
    analyse = models.UUIDField()
    le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-le']
        indexes = [models.Index(fields=['-le']), models.Index(fields=['analyse'])]

    def __str__(self):
        return f'{self.utilisateur} · {self.get_action_display()}'

    def save(self, *args, **kwargs):
        # Une trace modifiable ne prouverait plus rien.
        if not self._state.adding:
            raise TraceModifiee
        super().save(*args, **kwargs)
