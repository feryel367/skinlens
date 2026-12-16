"""Filtres de liste validés comme un formulaire : un paramètre invalide donne une 400,
jamais un filtre ignoré en silence."""

from django.db.models import Q
from rest_framework import serializers


class Filtres(serializers.Serializer):
    du = serializers.DateField(required=False)
    au = serializers.DateField(required=False)

    date = 'cree_le'
    champs = {}  # paramètre -> lookup ORM
    recherche = []  # lookups combinés en OU par le paramètre q

    def validate(self, filtres):
        if filtres.get('du') and filtres.get('au') and filtres['du'] > filtres['au']:
            raise serializers.ValidationError({'au': ['La date de fin précède la date de début.']})
        return filtres

    def appliquer(self, queryset):
        f = dict(self.validated_data)
        conditions = {self.champs[cle]: valeur for cle, valeur in f.items() if cle in self.champs}
        if 'du' in f:
            conditions[f'{self.date}__date__gte'] = f['du']
        if 'au' in f:
            conditions[f'{self.date}__date__lte'] = f['au']
        queryset = queryset.filter(**conditions)
        if f.get('q'):
            condition = Q()
            for lookup in self.recherche:
                condition |= Q(**{lookup: f['q']})
            queryset = queryset.filter(condition)
        return queryset


def filtrer(queryset, parametres, classe_filtres):
    # .dict() : sur un QueryDict, DRF lirait un booléen absent comme « faux ».
    filtres = classe_filtres(data=parametres.dict())
    filtres.is_valid(raise_exception=True)
    return filtres.appliquer(queryset)
