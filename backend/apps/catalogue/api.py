from core.api_utils import make_serializer, make_viewset

from .models import (
    CategorieProduit,
    ConfigSerieDocument,
    LotLancementSerie,
    ProduitFini,
)

CategorieSerializer = make_serializer(CategorieProduit)
ConfigSerieSerializer = make_serializer(ConfigSerieDocument)
ProduitFiniSerializer = make_serializer(ProduitFini)
LotSerializer = make_serializer(LotLancementSerie, read_only=["id_lot"])

CategorieViewSet = make_viewset(CategorieProduit, CategorieSerializer, privilege="GESTION_CATALOGUE", search=["libelle_categorie"])
ConfigSerieViewSet = make_viewset(ConfigSerieDocument, ConfigSerieSerializer, privilege="GESTION_CATALOGUE")
ProduitFiniViewSet = make_viewset(
    ProduitFini,
    ProduitFiniSerializer,
    privilege="GESTION_CATALOGUE",
    search=["code_produit", "designation"],
    filter_fields=["id_categorie"],
)
LotViewSet = make_viewset(
    LotLancementSerie,
    LotSerializer,
    privilege="GESTION_CATALOGUE",
    search=["num_lot", "prefixe_serie"],
    filter_fields=["statut_prod", "id_produit"],
)