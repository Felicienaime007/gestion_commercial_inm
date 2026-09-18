from core.api_utils import make_serializer, make_viewset

from .models import Caisse, LivreCaisse, LivreQuittance, Quittance, Reglement

CaisseSerializer = make_serializer(Caisse, read_only=["id_caisse"])
ReglementSerializer = make_serializer(Reglement, read_only=["id_reglement"])
LivreQuittanceSerializer = make_serializer(LivreQuittance, read_only=["id_livre"])
QuittanceSerializer = make_serializer(Quittance)
LivreCaisseSerializer = make_serializer(LivreCaisse)

CaisseViewSet = make_viewset(
    Caisse, CaisseSerializer, privilege="ENCAISSER_QUITTANCE", search=["code_caisse", "libelle_caisse"]
)
ReglementViewSet = make_viewset(
    Reglement,
    ReglementSerializer,
    privilege="ENCAISSER_QUITTANCE",
    search=["num_virement_tresor"],
    filter_fields=["mode_reglement", "id_facture"],
    ordering=["-id_reglement"],
)
LivreQuittanceViewSet = make_viewset(
    LivreQuittance,
    LivreQuittanceSerializer,
    privilege="ENCAISSER_QUITTANCE",
    filter_fields=["statut_livre", "annee_ouverture"],
)
QuittanceViewSet = make_viewset(
    Quittance, QuittanceSerializer, privilege="ENCAISSER_QUITTANCE", filter_fields=["id_livre", "id_caisse"]
)
LivreCaisseViewSet = make_viewset(
    LivreCaisse,
    LivreCaisseSerializer,
    privilege="ENCAISSER_QUITTANCE",
    filter_fields=["type_operation", "id_caisse"],
    ordering=["-id_livre_caisse"],
)