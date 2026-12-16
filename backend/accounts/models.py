import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class Role(models.TextChoices):
    PATIENT = 'patient', 'Patient'
    PRATICIEN = 'praticien', 'Praticien'
    ADMIN = 'admin', 'Administrateur'


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **champs):
        if not email:
            raise ValueError("L'e-mail est obligatoire.")
        user = self.model(email=email.strip().lower(), **champs)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **champs):
        champs.update(role=Role.ADMIN, is_staff=True, is_superuser=True)
        return self.create_user(email, password, **champs)


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None
    email = models.EmailField('e-mail', unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.PATIENT)
    specialite = models.CharField(max_length=100, blank=True)
    clerk_id = models.CharField(max_length=64, unique=True, null=True, blank=True, editable=False)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email
