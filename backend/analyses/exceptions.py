from rest_framework.exceptions import APIException


class ConsentementRequis(APIException):
    status_code = 403
    default_detail = 'Votre consentement est requis avant de soumettre une image.'
    default_code = 'consentement_requis'


class LesionNonVide(APIException):
    status_code = 409
    default_detail = 'Supprimez d’abord les images de cette lésion.'
    default_code = 'lesion_non_vide'


class AnalyseVerrouillee(APIException):
    status_code = 409
    default_detail = 'Cette analyse est validée : elle ne peut plus être supprimée.'
    default_code = 'analyse_verrouillee'


class AnalyseDejaTraitee(APIException):
    status_code = 409
    default_detail = 'Cette analyse a déjà un résultat.'
    default_code = 'analyse_deja_traitee'


class AnalyseNonValidable(APIException):
    status_code = 409
    default_detail = (
        'Cette analyse n’attend pas de validation : elle est déjà validée ou sans résultat.'
    )
    default_code = 'analyse_non_validable'


class AnalyseNonValidee(APIException):
    status_code = 409
    default_detail = 'Cette analyse n’a pas encore été validée par un praticien.'
    default_code = 'analyse_non_validee'


class AnalyseImpossible(APIException):
    status_code = 503
    default_detail = "Le service d'analyse est indisponible, réessayez plus tard."
    default_code = 'analyse_impossible'
