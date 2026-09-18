from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Privilege, Role, Utilisateur
from .permissions import RequirePrivilege
from .serializers import (
    CustomTokenObtainPairSerializer,
    PrivilegeSerializer,
    RoleSerializer,
    UtilisateurCreateSerializer,
    UtilisateurSerializer,
)


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def moi(request):
    return Response(UtilisateurSerializer(request.user).data)


class UtilisateurViewSet(viewsets.ModelViewSet):
    queryset = Utilisateur.objects.all().order_by("-id_utilisateur")
    serializer_class = UtilisateurCreateSerializer
    permission_classes = [RequirePrivilege]
    action_privilege = {"create": "CREER_UTILISATEUR", "update": "CREER_UTILISATEUR", "partial_update": "CREER_UTILISATEUR", "destroy": "CREER_UTILISATEUR"}
    search_fields = ["identifiant", "matricule", "nom_complet"]

    def get_serializer_class(self):
        if self.action in ("list", "retrieve"):
            return UtilisateurSerializer
        return UtilisateurCreateSerializer


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all().order_by("id_role")
    serializer_class = RoleSerializer
    permission_classes = [RequirePrivilege]
    action_privilege = {"create": "AFFECTER_ROLE", "update": "CONFIGUR_PRIVILEGE", "partial_update": "CONFIGUR_PRIVILEGE", "destroy": "CONFIGUR_PRIVILEGE"}
    search_fields = ["libelle_role"]


class PrivilegeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Privilege.objects.all().order_by("code_action")
    serializer_class = PrivilegeSerializer
    search_fields = ["code_action", "description"]