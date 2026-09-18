from django.core.exceptions import ValidationError
from django.db import models

from apps.territorial.models import Fokontany


class Organisme(models.Model):
    id_organisme = models.AutoField(primary_key=True)
    nom_organisme = models.CharField(max_length=150)
    code_institutionnel = models.CharField(max_length=50, unique=True, null=True, blank=True)

    class Meta:
        db_table = "ORGANISME"

    def __str__(self):
        return self.nom_organisme


class Client(models.Model):
    TYPE_CLIENT = (
        ("MINISTERE", "Ministère"),
        ("CTD", "Collectivité Territoriale"),
        ("ORGANISME", "Organisme public"),
        ("PRIVE", "Privé"),
        ("SIMPLE", "Client comptoir"),
    )

    id_client = models.AutoField(primary_key=True)
    code_soa = models.CharField(max_length=50, unique=True, null=True, blank=True)
    nom_client = models.CharField(max_length=150)
    type_client = models.CharField(max_length=20, choices=TYPE_CLIENT)
    adresse = models.TextField(null=True, blank=True)
    telephone = models.CharField(max_length=30, null=True, blank=True)
    cin_ou_nif = models.CharField(max_length=50, null=True, blank=True)
    id_fokontany = models.ForeignKey(Fokontany, on_delete=models.PROTECT, db_column="id_fokontany", related_name="clients")
    id_organisme = models.ForeignKey(Organisme, on_delete=models.PROTECT, db_column="id_organisme", related_name="clients", null=True, blank=True)

    class Meta:
        db_table = "CLIENT"
        constraints = [
            # RG-02 : code_soa obligatoire et unique si État, NULL sinon.
            models.CheckConstraint(
                check=models.Q(
                    models.Q(type_client__in=["MINISTERE", "CTD"], code_soa__isnull=False)
                    | models.Q(type_client__in=["ORGANISME", "PRIVE", "SIMPLE"], code_soa__isnull=True)
                ),
                name="ck_client_code_soa",
            )
        ]

    def clean(self):
        super().clean()
        # RG-02 : validation métier côté application
        if self.type_client in ("MINISTERE", "CTD"):
            if not self.code_soa:
                raise ValidationError({"code_soa": "Le code SOA est obligatoire pour les clients État (Ministère/CTD)."})
        else:
            if self.code_soa:
                raise ValidationError({"code_soa": "Le code SOA doit être vide pour les clients Privé/Organisme/Simple."})

    @property
    def est_public(self):
        return self.type_client in ("MINISTERE", "CTD", "ORGANISME")

    @property
    def encours_impaye(self):
        from apps.commercial.models import Facture

        total = 0.0
        for facture in Facture.objects.filter(id_client=self, statut_paiement__in=["NON_PAYEE", "PARTIEL"]):
            total += float(facture.montant_restant)
        return total

    def has_solvabilite(self):
        return hasattr(self, "solvabilite")

    def __str__(self):
        return f"{self.nom_client} ({self.get_type_client_display()})"


class SolvabiliteClient(models.Model):
    """RG-03 : fiche de risque unique, réservée aux clients PRIVE."""

    id_solvabilite = models.AutoField(primary_key=True)
    score_credit = models.IntegerField(default=0)
    plafond_encours = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    statut_blocage = models.SmallIntegerField(default=0, choices=((0, "Actif"), (1, "Bloqué")))
    id_client = models.OneToOneField(Client, on_delete=models.CASCADE, db_column="id_client", related_name="solvabilite")

    class Meta:
        db_table = "SOLVABILITE_CLIENT"
        constraints = [models.CheckConstraint(check=models.Q(statut_blocage__in=[0, 1]), name="ck_solvabilite_blocage")]

    @property
    def bloque(self):
        return self.statut_blocage == 1 and self.plafond_encours <= self.id_client.encours_impaye

    def authorize_encours(self, montant_ttc: float) -> bool:
        """True si la commande peut être engagée (RG-03)."""
        if self.statut_blocage == 1:
            return False
        return (float(self.id_client.encours_impaye) + montant_ttc) <= float(self.plafond_encours)