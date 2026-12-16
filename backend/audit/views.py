from rest_framework.generics import ListAPIView

from accounts.permissions import EstAdmin
from audit.models import Trace
from audit.serializers import FiltresJournal, TraceSerializer
from config.filtres import filtrer


class JournalView(ListAPIView):
    """US6.2 : lecture seule, aucune route n'écrit ni n'efface une trace."""

    permission_classes = [EstAdmin]
    serializer_class = TraceSerializer

    def get_queryset(self):
        traces = Trace.objects.select_related('utilisateur')
        return filtrer(traces, self.request.query_params, FiltresJournal)
