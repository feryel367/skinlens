from audit.models import Trace


def tracer(utilisateur, action, analyse):
    Trace.objects.create(utilisateur=utilisateur, action=action, analyse=analyse.pk)
