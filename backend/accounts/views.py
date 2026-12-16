from django.conf import settings
from rest_framework import status
from rest_framework.filters import SearchFilter
from rest_framework.generics import ListCreateAPIView, RetrieveAPIView, UpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.models import User
from accounts.permissions import EstAdmin
from accounts.serializers import (
    CompteSerializer,
    ConnexionSerializer,
    CreationPraticienSerializer,
    InscriptionSerializer,
    UtilisateurSerializer,
)

COOKIE_REFRESH = 'skinlens_refresh'
CHEMIN_COOKIE = '/api/auth/'


def poser_cookie_refresh(reponse, jeton):
    """JavaScript ne peut pas lire ce cookie, et un autre site ne peut pas l'envoyer."""
    reponse.set_cookie(
        COOKIE_REFRESH,
        str(jeton),
        max_age=settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'],
        path=CHEMIN_COOKIE,
        httponly=True,
        samesite='Strict',
        secure=not settings.DEBUG,
    )


class MoiView(RetrieveAPIView):
    serializer_class = UtilisateurSerializer

    def get_object(self):
        return self.request.user


class ComptesView(ListCreateAPIView):
    permission_classes = [EstAdmin]
    filter_backends = [SearchFilter]
    search_fields = ['email', 'first_name', 'last_name']

    def get_queryset(self):
        comptes = User.objects.order_by('-date_joined')
        role = self.request.query_params.get('role')
        return comptes.filter(role=role) if role else comptes

    def get_serializer_class(self):
        return CreationPraticienSerializer if self.request.method == 'POST' else CompteSerializer


class CompteDetailView(UpdateAPIView):
    permission_classes = [EstAdmin]
    queryset = User.objects.all()
    serializer_class = CompteSerializer
    http_method_names = ['patch']


class InscriptionView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request):
        serializer = InscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh = RefreshToken.for_user(serializer.save())
        reponse = Response({'access': str(refresh.access_token)}, status=status.HTTP_201_CREATED)
        poser_cookie_refresh(reponse, refresh)
        return reponse


class ConnexionView(TokenObtainPairView):
    serializer_class = ConnexionSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request, *args, **kwargs):
        reponse = super().post(request, *args, **kwargs)
        poser_cookie_refresh(reponse, reponse.data.pop('refresh'))
        return reponse


class RafraichirView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        if not request.COOKIES.get(COOKIE_REFRESH):
            raise InvalidToken
        return super().post(request, *args, **kwargs)

    def get_serializer(self, *args, **kwargs):
        kwargs['data'] = {'refresh': self.request.COOKIES[COOKIE_REFRESH]}
        return super().get_serializer(*args, **kwargs)


class DeconnexionView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        reponse = Response(status=status.HTTP_204_NO_CONTENT)
        reponse.delete_cookie(COOKIE_REFRESH, path=CHEMIN_COOKIE, samesite='Strict')
        return reponse
