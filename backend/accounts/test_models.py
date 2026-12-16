import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from accounts.models import Role

User = get_user_model()
pytestmark = [pytest.mark.integration, pytest.mark.django_db]


# IT-U01
def test_un_nouvel_utilisateur_est_patient_par_defaut():
    user = User.objects.create_user('sara@exemple.tn', 'motdepasse-solide')

    assert user.role == Role.PATIENT
    assert user.is_staff is False


# IT-U02
def test_le_mot_de_passe_est_hache():
    user = User.objects.create_user('sara@exemple.tn', 'motdepasse-solide')

    assert user.password != 'motdepasse-solide'
    assert user.check_password('motdepasse-solide')


# IT-U03
def test_l_email_est_normalise():
    user = User.objects.create_user('  Sara@Exemple.TN ', 'motdepasse-solide')

    assert user.email == 'sara@exemple.tn'


# IT-U04 : échec attendu
@pytest.mark.parametrize('email', ['', None])
def test_email_obligatoire(email):
    with pytest.raises(ValueError, match='e-mail est obligatoire'):
        User.objects.create_user(email, 'motdepasse-solide')


# IT-U05 : échec attendu
def test_email_unique_sans_tenir_compte_de_la_casse():
    User.objects.create_user('sara@exemple.tn', 'motdepasse-solide')

    with pytest.raises(IntegrityError):
        User.objects.create_user('SARA@exemple.tn', 'motdepasse-solide')


# IT-U06
def test_superuser_a_le_role_admin():
    admin = User.objects.create_superuser('admin@exemple.tn', 'motdepasse-solide')

    assert admin.role == Role.ADMIN
    assert admin.is_staff and admin.is_superuser
