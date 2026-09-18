"""Routes API SIGCC — enregistrement centralisé de tous les ViewSets."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.authentication.views import CustomTokenObtainPairView, UtilisateurViewSet, RoleViewSet, PrivilegeViewSet, moi
from apps.territorial.api import (
    ProvinceViewSet,
    RegionViewSet,
    DistrictViewSet,
    CommuneViewSet,
    FokontanyViewSet,
)
from apps.tiers.api import OrganismeViewSet, ClientViewSet, SolvabiliteViewSet
from apps.budgets.api import (
    TypeFinancementViewSet,
    BudgetViewSet,
    LigneBudgetaireViewSet,
    PrevisionBudgetaireViewSet,
    EngagementViewSet,
)
from apps.commercial.views import (
    DevisViewSetWithPDF as DevisViewSet,
    CommandeViewSetWithPDF as CommandeViewSet,
    FactureViewSetWithPDF as FactureViewSet,
    AvoirViewSetWithPDF as AvoirViewSet,
)
from apps.commercial.api import (
    PlanificationViewSet,
    LignePlanificationViewSet,
    LigneDevisViewSet,
    LigneCommandeViewSet,
    LigneFactureViewSet,
    LigneAvoirViewSet,
)
from apps.catalogue.api import (
    CategorieViewSet,
    ConfigSerieViewSet,
    ProduitFiniViewSet,
    LotViewSet,
)
from apps.logistique.views import BonLivraisonViewSetWithPDF as BonLivraisonViewSet
from apps.logistique.api import (
    PreparationViewSet,
    LignePreparationViewSet,
    LigneLivraisonViewSet,
    MouvementViewSet,
    ReservationViewSet,
)
from apps.stock.api import (
    MagasinDepotViewSet,
    EmplacementViewSet,
    LigneStockViewSet,
)
from apps.tresorerie.views import QuittanceViewSetWithPDF as QuittanceViewSet
from apps.tresorerie.api import (
    CaisseViewSet,
    ReglementViewSet,
    LivreQuittanceViewSet,
    LivreCaisseViewSet,
)
from apps.recouvrement.api import RecouvrementViewSet, LigneRecouvrementViewSet
from apps.audit.api import AuditTrailViewSet

router = DefaultRouter()

# Authentification & RBAC
router.register(r"auth/utilisateurs", UtilisateurViewSet, basename="utilisateur")
router.register(r"auth/roles", RoleViewSet, basename="role")
router.register(r"auth/privileges", PrivilegeViewSet, basename="privilege")

# Bloc 1 : Territorial
router.register(r"territorial/provinces", ProvinceViewSet, basename="province")
router.register(r"territorial/regions", RegionViewSet, basename="region")
router.register(r"territorial/districts", DistrictViewSet, basename="district")
router.register(r"territorial/communes", CommuneViewSet, basename="commune")
router.register(r"territorial/fokontany", FokontanyViewSet, basename="fokontany")

# Bloc 2 : Tiers & Clients
router.register(r"tiers/organismes", OrganismeViewSet, basename="organisme")
router.register(r"tiers/clients", ClientViewSet, basename="client")
router.register(r"tiers/solvabilites", SolvabiliteViewSet, basename="solvabilite")

# Bloc 3 : Budgets
router.register(r"budgets/types-financement", TypeFinancementViewSet, basename="type-financement")
router.register(r"budgets/budgets", BudgetViewSet, basename="budget")
router.register(r"budgets/lignes", LigneBudgetaireViewSet, basename="ligne-budgetaire")
router.register(r"budgets/previsions", PrevisionBudgetaireViewSet, basename="prevision-budgetaire")
router.register(r"budgets/engagements", EngagementViewSet, basename="engagement")

# Bloc 4 : Commercial (Cycle documentaire)
router.register(r"commercial/planifications", PlanificationViewSet, basename="planification")
router.register(r"commercial/lignes-planification", LignePlanificationViewSet, basename="ligne-planification")
router.register(r"commercial/devis", DevisViewSet, basename="devis")
router.register(r"commercial/lignes-devis", LigneDevisViewSet, basename="ligne-devis")
router.register(r"commercial/commandes", CommandeViewSet, basename="commande")
router.register(r"commercial/lignes-commande", LigneCommandeViewSet, basename="ligne-commande")
router.register(r"commercial/factures", FactureViewSet, basename="facture")
router.register(r"commercial/lignes-facture", LigneFactureViewSet, basename="ligne-facture")
router.register(r"commercial/avoirs", AvoirViewSet, basename="avoir")
router.register(r"commercial/lignes-avoir", LigneAvoirViewSet, basename="ligne-avoir")

# Bloc 5 : Catalogue & Séries
router.register(r"catalogue/categories", CategorieViewSet, basename="categorie")
router.register(r"catalogue/config-series", ConfigSerieViewSet, basename="config-serie")
router.register(r"catalogue/produits", ProduitFiniViewSet, basename="produit-fini")
router.register(r"catalogue/lots", LotViewSet, basename="lot")

# Bloc 6 : Logistique & Stock
router.register(r"logistique/preparations", PreparationViewSet, basename="preparation")
router.register(r"logistique/lignes-preparation", LignePreparationViewSet, basename="ligne-preparation")
router.register(r"logistique/bons-livraison", BonLivraisonViewSet, basename="bon-livraison")
router.register(r"logistique/lignes-livraison", LigneLivraisonViewSet, basename="ligne-livraison")
router.register(r"logistique/mouvements", MouvementViewSet, basename="mouvement")
router.register(r"logistique/reservations", ReservationViewSet, basename="reservation")

router.register(r"stock/magasins", MagasinDepotViewSet, basename="magasin")
router.register(r"stock/emplacements", EmplacementViewSet, basename="emplacement")
router.register(r"stock/lignes-stock", LigneStockViewSet, basename="ligne-stock")

# Bloc 7 : Trésorerie & Quittances
router.register(r"tresorerie/caisses", CaisseViewSet, basename="caisse")
router.register(r"tresorerie/reglements", ReglementViewSet, basename="reglement")
router.register(r"tresorerie/livres-quittance", LivreQuittanceViewSet, basename="livre-quittance")
router.register(r"tresorerie/quittances", QuittanceViewSet, basename="quittance")
router.register(r"tresorerie/livres-caisse", LivreCaisseViewSet, basename="livre-caisse")

# Bloc 8 : Recouvrement
router.register(r"recouvrement/dossiers", RecouvrementViewSet, basename="recouvrement")
router.register(r"recouvrement/lignes", LigneRecouvrementViewSet, basename="ligne-recouvrement")

# Bloc 9 : Audit
router.register(r"audit/trails", AuditTrailViewSet, basename="audit-trail")

urlpatterns = [
    path("token/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("moi/", moi, name="moi"),
    path("", include(router.urls)),
]