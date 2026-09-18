from core.api_utils import make_serializer, make_viewset

from .models import Client, Organisme, SolvabiliteClient

OrganismeSerializer = make_serializer(Organisme, extra_props=(), write_only=())
ClientSerializer = make_serializer(
    Client,
    extra_props=["est_public", "encours_impaye"],
    read_only=["id_client"],
)
SolvabiliteSerializer = make_serializer(
    SolvabiliteClient,
    extra_props=["bloque"],
    read_only=["id_solvabilite"],
)

OrganismeViewSet = make_viewset(
    Organisme, OrganismeSerializer, privilege="GESTION_BUDGET", search=["nom_organisme", "code_institutionnel"]
)
ClientViewSet = make_viewset(
    Client,
    ClientSerializer,
    privilege="GESTION_CLIENT",
    search=["nom_client", "code_soa", "cin_ou_nif", "telephone"],
    ordering=["-id_client"],
)
SolvabiliteViewSet = make_viewset(
    SolvabiliteClient, SolvabiliteSerializer, privilege="GESTION_CLIENT", filter_fields=["id_client"]
)