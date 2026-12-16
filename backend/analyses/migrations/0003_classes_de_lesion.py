from django.db import migrations

CLASSES = [
    ('akiec', 'Kératose actinique', True),
    ('bcc', 'Carcinome basocellulaire', True),
    ('bkl', 'Lésion kératosique bénigne', False),
    ('df', 'Dermatofibrome', False),
    ('mel', 'Mélanome', True),
    ('nv', 'Nævus', False),
    ('vasc', 'Lésion vasculaire', False),
]


def creer_classes(apps, schema_editor):
    ClasseLesion = apps.get_model('analyses', 'ClasseLesion')
    ClasseLesion.objects.bulk_create(
        ClasseLesion(code=code, libelle=libelle, est_maligne=maligne)
        for code, libelle, maligne in CLASSES
    )


def supprimer_classes(apps, schema_editor):
    apps.get_model('analyses', 'ClasseLesion').objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [('analyses', '0002_classelesion_analyse_carte_analyse_est_incertaine_and_more')]

    operations = [migrations.RunPython(creer_classes, supprimer_classes)]
