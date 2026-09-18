from core.api_utils import make_serializer, make_viewset

from .models import (
    BonLivraison,
    LigneLivraison,
    LignePreparation,
    MouvementStock,
    PreparationCommande,
    ReservationStock,
)

PreparationSerializer = make_serializer(PreparationCommande, extra_props=(), read_only=[])
LignePreparationSerializer = make_serializer(LignePreparation)
BonLivraisonSerializer = make_serializer(BonLivraison)
LigneLivraisonSerializer = make_serializer(LigneLivraison)
MouvementSerializer = make_serializer(MouvementStock)
ReservationSerializer = make_serializer(ReservationStock)

PreparationViewSet = make_viewset(
    PreparationCommande,
    PreparationSerializer,
    privilege="MAJ_STOCK",
    filter_fields=["statut_prepa", "id_commande"],
    ordering=["-id_preparation"],
)
LignePreparationViewSet = make_viewset(
    LignePreparation, LignePreparationSerializer, privilege="MAJ_STOCK", filter_fields=["id_preparation"]
)
BonLivraisonViewSet = make_viewset(
    BonLivraison, BonLivraisonSerializer, privilege="MAJ_STOCK", search=["num_bl"], filter_fields=["id_facture"]
)
LigneLivraisonViewSet = make_viewset(
    LigneLivraison, LigneLivraisonSerializer, privilege="MAJ_STOCK", filter_fields=["id_livraison"]
)
MouvementViewSet = make_viewset(
    MouvementStock,
    MouvementSerializer,
    privilege="MAJ_STOCK",
    filter_fields=["type_mouvement", "id_produit", "id_livraison"],
    ordering=["-id_mouvement"],
)
ReservationViewSet = make_viewset(
    ReservationStock, ReservationSerializer, privilege="MAJ_STOCK", filter_fields=["id_preparation", "id_produit"]
)