from rest_framework.permissions import BasePermission

from accounts.models import Role


class ARole(BasePermission):
    role = None

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == self.role


class EstPatient(ARole):
    role = Role.PATIENT


class EstPraticien(ARole):
    role = Role.PRATICIEN


class EstAdmin(ARole):
    role = Role.ADMIN
