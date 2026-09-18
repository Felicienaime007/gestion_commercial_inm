from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class Caisse(models.Model):
    id_caisse = models.AutoField(primary_key=True)
    code_caisse = models.CharField(max_length=20, unique=True)
    libelle_caisse = models.CharField(max_length=100)
    solde_actuel = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    class Meta:
        db_table = "CAISSE"

    def __str__(self):
        return f"{self.code_caisse} — {self.libelle_caisse}"


class Reglement(models.Model):
    MODE = (("QUITTANCE", "Quittance"), ("VIREMENT_TRESOR", "Virement Trésor"))
    STATUT = (("EN_ATTENTE", "En attente"), ("FACTURE", "Facturé"))

    id_reglement = models.AutoField(primary_key=True)
    mode_reglement = models.CharField(max_length=30, choices=MODE)
    date_reglement = models.DateTimeField()
    montant_regle = models.DecimalField(max_digits=15, decimal_places=2)
    num_virement_tresor = models.CharField(max_length=100, unique=True, null=True, blank=True)
    statut_reglement = models.CharField(max_length=20, choices=STATUT, default="EN_ATTENTE")
    id_facture = models.ForeignKey(
        "commercial.Facture", on_delete=models.PROTECT, db_column="id_facture", related_name="reglements"
    )
    id_caisse = models.ForeignKey(
        Caisse, on_delete=models.PROTECT, db_column="id_caisse", related_name="reglements", null=True, blank=True
    )

    class Meta:
        db_table = "REGLEMENT"

    def clean(self):
        super().clean()
        # RG-17 : virement trésor nécessite num_virement_tresor
        if self.mode_reglement == "VIREMENT_TRESOR" and not self.num_virement_tresor:
            raise ValidationError("Un virement Trésor doit avoir un numéro de virement unique.")
        # Pour les quittances, une caisse est obligatoire
        if self.mode_reglement == "QUITTANCE" and not self.id_caisse:
            raise ValidationError("Un règlement par quittance doit être associé à une caisse.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Règlement {self.id_reglement} — {self.montant_regle}"


class LivreQuittance(models.Model):
    STATUT = (("OUVERT", "Ouvert"), ("CLOTURE", "Clôturé"))

    id_livre = models.AutoField(primary_key=True)
    numero_livre = models.IntegerField()
    annee_ouverture = models.IntegerField()
    statut_livre = models.CharField(max_length=20, choices=STATUT)

    class Meta:
        db_table = "LIVRE_QUITTANCE"
        constraints = [models.UniqueConstraint(fields=["numero_livre", "annee_ouverture"], name="uk_livre_quittance")]

    def __str__(self):
        return f"Livre n°{self.numero_livre}/{self.annee_ouverture}"


class Quittance(models.Model):
    A = "A"
    ATTRIBUTS_VOLET = [(A, "A"), ("B", "B"), ("C", "C"), ("D", "D"), ("E", "E")]

    id_quittance = models.AutoField(primary_key=True)
    num_feuille = models.IntegerField()
    attribut_volet = models.CharField(max_length=1, choices=ATTRIBUTS_VOLET, default=A)
    date_emission = models.DateTimeField(auto_now_add=True)
    id_livre = models.ForeignKey(LivreQuittance, on_delete=models.PROTECT, db_column="id_livre", related_name="quittances")
    id_reglement = models.OneToOneField(
        Reglement, on_delete=models.SET_NULL, db_column="id_reglement", related_name="quittance", null=True, blank=True
    )
    id_caisse = models.ForeignKey(Caisse, on_delete=models.PROTECT, db_column="id_caisse", related_name="quittances")

    class Meta:
        db_table = "QUITTANCE"
        constraints = [
            models.UniqueConstraint(
                fields=["id_livre", "num_feuille", "attribut_volet"], name="uk_quittance_feuille_volet"
            ),
            # RG-15 : numéro de feuille borné 1..50.
            models.CheckConstraint(check=models.Q(num_feuille__gte=1, num_feuille__lte=50), name="ck_quittance_feuille"),
        ]

    def __str__(self):
        return f"Quittance {self.id_livre.numero_livre} — feuille {self.num_feuille}{self.attribut_volet}"


class LivreCaisse(models.Model):
    TYPE_OPERATION = (("ENTREE", "Encaissement"), ("SORTIE", "Décaissement"))

    id_livre_caisse = models.AutoField(primary_key=True)
    date_operation = models.DateTimeField(auto_now_add=True)
    type_operation = models.CharField(max_length=30, choices=TYPE_OPERATION)
    montant_op = models.DecimalField(max_digits=15, decimal_places=2)
    id_caisse = models.ForeignKey(Caisse, on_delete=models.PROTECT, db_column="id_caisse", related_name="operations")
    id_reglement = models.ForeignKey(Reglement, on_delete=models.PROTECT, db_column="id_reglement", related_name="livre_caisse", null=True, blank=True)

    class Meta:
        db_table = "LIVRE_CAISSE"

    @property
    def solde_apres(self):
        """Solde cumulé de la caisse (recalculé depuis le solde_actuel enregistré)."""
        op = self.id_caisse
        solde = Decimal(0)
        total_plus = sum(x.montant_op for x in op.operations.filter(type_operation="ENTREE"))
        total_moins = sum(x.montant_op for x in op.operations.filter(type_operation="SORTIE"))
        solde = total_plus - total_moins
        return solde


# RG-16 : Signal pour créer automatiquement une ligne LivreCaisse à chaque règlement
@receiver(post_save, sender=Reglement)
def create_livre_caisse_on_reglement(sender, instance, created, **kwargs):
    if created and instance.id_caisse:
        # Déterminer le type d'opération (entrée pour les règlements)
        type_op = "ENTREE"
        LivreCaisse.objects.create(
            type_operation=type_op,
            montant_op=instance.montant_regle,
            id_caisse=instance.id_caisse,
            id_reglement=instance,
        )
        # Mettre à jour le solde de la caisse
        instance.id_caisse.solde_actuel += instance.montant_regle
        instance.id_caisse.save(update_fields=["solde_actuel"])