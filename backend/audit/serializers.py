from rest_framework import serializers

from audit.models import Action, Trace
from config.filtres import Filtres


class TraceSerializer(serializers.ModelSerializer):
    utilisateur = serializers.EmailField(source='utilisateur.email')
    role = serializers.CharField(source='utilisateur.role')
    action = serializers.CharField(source='get_action_display')

    class Meta:
        model = Trace
        fields = ['id', 'le', 'utilisateur', 'role', 'action', 'analyse']


class FiltresJournal(Filtres):
    q = serializers.CharField(required=False, max_length=100)
    action = serializers.ChoiceField(Action.choices, required=False)
    analyse = serializers.UUIDField(required=False)

    date = 'le'
    champs = {'action': 'action', 'analyse': 'analyse'}
    recherche = ['utilisateur__email__icontains']
