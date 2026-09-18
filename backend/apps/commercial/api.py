from core.api_utils import make_serializer, make_viewset

from .models import (
    Avoir,
    Commande,
    DevisProforma,
    Facture,
    LigneAvoir,
    LigneCommande,
    LigneDevis,
    LigneFacture,
    LignePlanification,
    PlanificationBesoin,
)

PlanificationSerializer = make_serializer(PlanificationBesoin)
LignePlanificationSerializer = make_serializer(LignePlanification)
DevisSerializer = make_serializer(DevisProforma, extra_props=["montant_ht", "tva", "montant_ttc"])
LigneDevisSerializer = make_serializer(LigneDevis)
CommandeSerializer = make_serializer(Commande, extra_props=["montant_ht", "tva", "montant_ttc"])
LigneCommandeSerializer = make_serializer(LigneCommande)
FactureSerializer = make_serializer(
    Facture,
    extra_props=["montant_ttc", "montant_regle", "montant_restant", "est_payee"],
)
LigneFactureSerializer = make_serializer(LigneFacture)
AvoirSerializer = make_serializer(Avoir, extra_props=["total_avoir"])
LigneAvoirSerializer = make_serializer(LigneAvoir)

PlanificationViewSet = make_viewset(
    PlanificationBesoin, PlanificationSerializer, privilege="CREER_COMMANDE", filter_fields=["id_client"]
)
LignePlanificationViewSet = make_viewset(
    LignePlanification, LignePlanificationSerializer, privilege="CREER_COMMANDE", filter_fields=["id_planification"]
)
DevisViewSet = make_viewset(
    DevisProforma, DevisSerializer, privilege="CREER_DEVIS", search=["num_devis"], filter_fields=["id_client"]
)
LigneDevisViewSet = make_viewset(
    LigneDevis, LigneDevisSerializer, privilege="CREER_DEVIS", filter_fields=["id_devis"]
)
CommandeViewSet = make_viewset(
    Commande,
    CommandeSerializer,
    privilege="CREER_COMMANDE",
    search=["num_commande"],
    filter_fields=["statut_commande", "id_client"],
    ordering=["-id_commande"],
)
LigneCommandeViewSet = make_viewset(
    LigneCommande, LigneCommandeSerializer, privilege="CREER_COMMANDE", filter_fields=["id_commande"]
)
FactureViewSet = make_viewset(
    Facture,
    FactureSerializer,
    privilege={"create": "CREER_FACTURE_VIREMENT", "*": "CREER_FACTURE_VIREMENT"},
    search=["num_facture"],
    filter_fields=["type_facturation", "statut_paiement", "id_client", "id_commande"],
    ordering=["-id_facture"],
)
LigneFactureViewSet = make_viewset(
    LigneFacture, LigneFactureSerializer, privilege="CREER_FACTURE_VIREMENT", filter_fields=["id_facture"]
)
AvoirViewSet = make_viewset(
    Avoir, AvoirSerializer, privilege="CREER_FACTURE_VIREMENT", search=["num_avoir"], filter_fields=["id_facture"]
)
LigneAvoirViewSet = make_viewset(
    LigneAvoir, LigneAvoirSerializer, privilege="CREER_FACTURE_VIREMENT", filter_fields=["id_avoir"]
)