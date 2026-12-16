"""Texte des e-mails automatiques. Jamais de diagnostic dans un e-mail au patient."""

from django.conf import settings
from django.utils import timezone

from accounts.models import Role, User
from automatisation.models import TypeNotification as T


def lien(chemin):
    return f'{settings.URL_FRONTEND.rstrip("/")}{chemin}'


def emails(role):
    return list(
        User.objects.filter(role=role, is_active=True)
        .order_by('email')
        .values_list('email', flat=True)
    )


def jour(date):
    return timezone.localtime(date).strftime('%d/%m/%Y')


def prenom(utilisateur):
    return utilisateur.first_name or 'Madame, Monsieur'


def element(type_, cle, destinataires, sujet, texte, chemin, **extra):
    return {
        'type': type_,
        'cle': str(cle),
        'destinataires': destinataires,
        'sujet': f'[SkinLens] {sujet}',
        'texte': texte,
        'lien': lien(chemin),
        **extra,
    }


def nom_praticien(praticien):
    return f'Dr {praticien.get_full_name()}' if praticien.get_full_name() else praticien.email


def pour_qui(analyse):
    """Le praticien affecté, sinon tous les praticiens actifs."""
    return [analyse.praticien.email] if analyse.praticien else emails(Role.PRATICIEN)


def motif_priorite(analyse):
    if analyse.classe_predite and analyse.classe_predite.est_maligne:
        return f'le modèle propose « {analyse.classe_predite.libelle} », une classe maligne'
    if analyse.est_incertaine:
        return 'le modèle doute (confiance sous le seuil)'
    return None


def nouvelle_analyse(analyse):
    """Aux praticiens : la prioritaire part tout de suite, les autres vont dans la file du jour."""
    motif = motif_priorite(analyse)
    sujet = 'Analyse prioritaire à examiner' if motif else 'Nouvelle analyse à examiner'
    image = analyse.get_type_image_display().lower()
    zone = analyse.lesion.get_localisation_display().lower()
    texte = f'Une image ({image}, {zone}) reçue le {jour(analyse.cree_le)} attend votre avis.'
    if motif:
        texte += f' Priorité : {motif}.'
    if analyse.praticien:
        texte += ' Elle vous est confiée.'
    return element(
        T.NOUVELLE_ANALYSE,
        analyse.pk,
        pour_qui(analyse),
        sujet,
        texte,
        f'/espace/revue/{analyse.pk}',
        prioritaire=motif is not None,
    )


def avis_disponible(analyse):
    patient = analyse.lesion.patient
    texte = (
        f'Bonjour {prenom(patient)}, un praticien a examiné votre image '
        f'du {jour(analyse.cree_le)}. '
        'Son avis vous attend dans votre espace SkinLens. Pour protéger vos données de santé, '
        "il n'est jamais envoyé par e-mail."
    )
    return element(
        T.AVIS_DISPONIBLE, analyse.pk, [patient.email], 'Un avis est disponible', texte, '/espace'
    )


def bloquee(analyse, maintenant):
    minutes = int((maintenant - analyse.cree_le).total_seconds() // 60)
    texte = (
        f'Une analyse est soumise depuis {minutes} min sans résultat : le service du modèle '
        'ne répond pas. n8n a tenté une relance automatique, sans succès. '
        "Vérifiez le service d'inférence."
    )
    return element(
        T.BLOQUEE,
        analyse.pk,
        emails(Role.ADMIN),
        'Analyse bloquée',
        texte,
        '/espace',
        analyse=str(analyse.pk),
    )


def rappel_24h(analyse, maintenant):
    heures = int((maintenant - analyse.cree_le).total_seconds() // 3600)
    texte = (
        f"Une analyse attend un avis depuis {heures} h. L'objectif est un avis en moins de 48 h."
    )
    return element(
        T.RAPPEL_24H,
        analyse.pk,
        pour_qui(analyse),
        'Analyse en attente depuis plus de 24 h',
        texte,
        f'/espace/revue/{analyse.pk}',
    )


def escalade_48h(analyse, maintenant, praticiens):
    """À l'administrateur : le cas en retard et les praticiens les moins chargés pour le relayer."""
    heures = int((maintenant - analyse.cree_le).total_seconds() // 3600)
    if analyse.praticien:
        situation = f'Elle est confiée à {nom_praticien(analyse.praticien)}, qui a reçu un rappel.'
    else:
        situation = "Elle n'est confiée à aucun praticien ; tous ont reçu un rappel."
    lignes = [
        f'Une analyse reçue le {jour(analyse.cree_le)} attend un avis depuis {heures} h : '
        f'le délai de 48 h est dépassé. {situation}',
        '',
        'Praticiens les moins chargés, à contacter :',
    ]
    autres = [p for p in praticiens if p != analyse.praticien][:3]
    lignes += [f'- {nom_praticien(p)} ({p.charge} en attente)' for p in autres]
    if not autres:
        lignes.append('- Aucun autre praticien actif : créez un compte praticien.')
    return element(
        T.ESCALADE_48H,
        analyse.pk,
        emails(Role.ADMIN),
        'Délai de 48 h dépassé',
        '\n'.join(lignes),
        '/espace',
    )


def message_non_lu(message, destinataire):
    from messagerie.services import lien_pour

    auteur = message.auteur.get_full_name() or message.auteur.email
    texte = (
        f'Bonjour {prenom(destinataire)}, {auteur} vous a écrit sur SkinLens au sujet d’une '
        "analyse. Connectez-vous pour lire et répondre : le message n'est jamais envoyé par "
        'e-mail.'
    )
    return element(
        T.MESSAGE_NON_LU,
        f'{message.pk}:{destinataire.pk}',
        [destinataire.email],
        'Vous avez un nouveau message',
        texte,
        lien_pour(destinataire, message.conversation.analyse),
    )
