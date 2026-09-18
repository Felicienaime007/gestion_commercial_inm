from core.api_utils import make_serializer, make_viewset

from .models import Emplacement, LigneStock, MagasinDepot

MagasinDepotSerializer = make_serializer(MagasinDepot, read_only=["id_magasin"])
EmplacementSerializer = make_serializer(Emplacement)
LigneStockSerializer = make_serializer(LigneStock, extra_props=["quantite_disponible"])

MagasinDepotViewSet = make_viewset(
    MagasinDepot, MagasinDepotSerializer, privilege="GESTION_STOCK", search=["nom_magasin", "code_depot"]
)
EmplacementViewSet = make_viewset(
    Emplacement, EmplacementSerializer, privilege="GESTION_STOCK", filter_fields=["id_magasin"]
)
LigneStockViewSet = make_viewset(
    LigneStock,
    LigneStockSerializer,
    privilege="GESTION_STOCK",
    filter_fields=["id_emplacement", "id_produit"],
    ordering=["-id"],
)