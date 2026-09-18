from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum


class TypeFinancement(models.Model):
    id_type_financement = models.AutoField(primary_key=True)
    libelle_financement = models.CharField(max_length=100)

    class Meta:
        db_table = "TYPE_FINANCEMENT"

    def __str__(self):
        return self.libelle_financement


class Budget(models.Model):
    id_budget = models.AutoField(primary_key=True)
    annee_budgetaire = models.IntegerField()
    montant_alloue = models.DecimalField(max_digits=15, decimal_places=2)
    id_organisme = models.ForeignKey("tiers.Organisme", on_delete=models.PROTECT, db_column="id_organisme", related_name="budgets")

    class Meta:
        db_table = "BUDGET"

    @property
    def total_lignes_disponibles(self):
        return float(self.lignes.aggregate(s=Sum("montant_disponible"))["s"] or 0)

    def clean(self):
        super().clean()
        # RG-04 : somme des lignes <= montant alloué (seulement si PK existe)
        if self.pk and self.total_lignes_disponibles > float(self.montant_alloue):
            raise ValidationError("La somme des lignes budgétaires ne peut pas dépasser le montant alloué.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Budget {self.annee_budgetaire} – {self.id_organisme_id}"


class LigneBudgetaire(models.Model):
    id_ligne_budget = models.AutoField(primary_key=True)
    code_article = models.CharField(max_length=50)
    libelle_ligne = models.CharField(max_length=255)
    montant_disponible = models.DecimalField(max_digits=15, decimal_places=2)
    id_budget = models.ForeignKey(Budget, on_delete=models.CASCADE, db_column="id_budget", related_name="lignes")
    id_type_financement = models.ForeignKey(TypeFinancement, on_delete=models.PROTECT, db_column="id_type_financement", related_name="lignes", null=True, blank=True)

    class Meta:
        db_table = "LIGNE_BUDGETAIRE"

    def __str__(self):
        return f"{self.code_article} — {self.libelle_ligne}"


class PrevisionBudgetaire(models.Model):
    id_prevision = models.AutoField(primary_key=True)
    montant_estime = models.DecimalField(max_digits=15, decimal_places=2)
    periode = models.CharField(max_length=50)
    id_ligne_budget = models.ForeignKey(LigneBudgetaire, on_delete=models.CASCADE, db_column="id_ligne_budget", related_name="previsions")

    class Meta:
        db_table = "PREVISION_BUDGETAIRE"


class EngagementBudget(models.Model):
    STATUT = (("EN_ATTENTE", "En attente"), ("APPROUVE", "Approuvé"), ("REJETE", "Rejeté"))

    id_engagement = models.AutoField(primary_key=True)
    num_engagement_cf = models.CharField(max_length=100, unique=True)
    montant_engage = models.DecimalField(max_digits=15, decimal_places=2)
    date_visa_cf = models.DateField()
    statut_engagement = models.CharField(max_length=30, choices=STATUT)
    id_ligne_budget = models.ForeignKey(LigneBudgetaire, on_delete=models.PROTECT, db_column="id_ligne_budget", related_name="engagements")
    id_client = models.ForeignKey("tiers.Client", on_delete=models.PROTECT, db_column="id_client", related_name="engagements")

    class Meta:
        db_table = "ENGAGEMENT_BUDGET"

    @property
    def est_approuve(self):
        return self.statut_engagement == "APPROUVE"

    def clean(self):
        super().clean()
        # RG-04 : montant_engage <= montant_disponible de la ligne
        if self.montant_engage > self.id_ligne_budget.montant_disponible:
            raise ValidationError("Le montant engagé dépasse le disponible sur la ligne budgétaire.")

    def save(self, *args, **kwargs):
        # RG-06 : déduction auto du montant_disponible à l'approbation
        is_new = self.pk is None
        old_statut = None
        if not is_new:
            old = EngagementBudget.objects.get(pk=self.pk)
            old_statut = old.statut_engagement

        self.full_clean()
        super().save(*args, **kwargs)

        # Si passage à APPROUVE (nouveau ou changement de statut)
        if self.statut_engagement == "APPROUVE" and old_statut != "APPROUVE":
            ligne = self.id_ligne_budget
            ligne.montant_disponible -= self.montant_engage
            ligne.save(update_fields=["montant_disponible"])

    def __str__(self):
        return self.num_engagement_cf