from core.api_utils import make_serializer, make_viewset

from .models import (
    Budget,
    EngagementBudget,
    LigneBudgetaire,
    PrevisionBudgetaire,
    TypeFinancement,
)

TypeFinancementSerializer = make_serializer(TypeFinancement)
BudgetSerializer = make_serializer(Budget, extra_props=["total_lignes_disponibles"])
LigneBudgetaireSerializer = make_serializer(LigneBudgetaire)
PrevisionBudgetaireSerializer = make_serializer(PrevisionBudgetaire)
EngagementSerializer = make_serializer(EngagementBudget, extra_props=["est_approuve"])

TypeFinancementViewSet = make_viewset(TypeFinancement, TypeFinancementSerializer, privilege="GESTION_BUDGET", search=["libelle_financement"])
BudgetViewSet = make_viewset(
    Budget, BudgetSerializer, privilege="GESTION_BUDGET", search=["annee_budgetaire"], filter_fields=["annee_budgetaire", "id_organisme"]
)
LigneBudgetaireViewSet = make_viewset(
    LigneBudgetaire,
    LigneBudgetaireSerializer,
    privilege="GESTION_BUDGET",
    search=["code_article", "libelle_ligne"],
    filter_fields=["id_budget"],
)
PrevisionBudgetaireViewSet = make_viewset(
    PrevisionBudgetaire, PrevisionBudgetaireSerializer, privilege="GESTION_BUDGET", filter_fields=["id_ligne_budget"]
)
EngagementViewSet = make_viewset(
    EngagementBudget,
    EngagementSerializer,
    privilege="GESTION_BUDGET",
    search=["num_engagement_cf"],
    filter_fields=["statut_engagement", "id_ligne_budget", "id_client"],
)