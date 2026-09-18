from core.api_utils import make_serializer, make_viewset

from .models import LigneRecouvrement, Recouvrement

RecouvrementSerializer = make_serializer(Recouvrement, extra_props=["total_a_recouvrer"])
LigneRecouvrementSerializer = make_serializer(LigneRecouvrement)

RecouvrementViewSet = make_viewset(
    Recouvrement,
    RecouvrementSerializer,
    privilege="GESTION_RECOUVREMENT",
    search=["num_dossier"],
    filter_fields=["statut_dossier", "niveau_relance"],
    ordering=["-id_recouvrement"],
)
LigneRecouvrementViewSet = make_viewset(
    LigneRecouvrement, LigneRecouvrementSerializer, privilege="GESTION_RECOUVREMENT", filter_fields=["id_recouvrement", "id_facture"]
)