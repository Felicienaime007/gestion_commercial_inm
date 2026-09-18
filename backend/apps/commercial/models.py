from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class PlanificationBesoin(models.Model):
    id_planification = models.AutoField(primary_key=True)
    date_planif = models.DateField()
    periode_cible = models.CharField(max_length=50)
    id_client = models.ForeignKey("tiers.Client", on_delete=models.PROTECT, db_column="id_client", related_name="planifications")

    class Meta:
        db_table = "PLANIFICATION_BESOIN"


class LignePlanification(models.Model):
    id = models.AutoField(primary_key=True)
    id_planification = models.ForeignKey(PlanificationBesoin, on_delete=models.CASCADE, db_column="id_planification", related_name="lignes")
    id_produit = models.ForeignKey("catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_planif")
    quantite_estimee = models.IntegerField()

    class Meta:
        db_table = "LIGNE_PLANIFICATION"
        constraints = [models.UniqueConstraint(fields=["id_planification", "id_produit"], name="uk_ligne_planif")]


class DevisProforma(models.Model):
    id_devis = models.AutoField(primary_key=True)
    num_devis = models.CharField(max_length=50, unique=True)
    date_devis = models.DateField()
    validite_jours = models.IntegerField(default=30)
    id_client = models.ForeignKey("tiers.Client", on_delete=models.PROTECT, db_column="id_client", related_name="devis")

    class Meta:
        db_table = "DEVIS_PROFORMA"

    @property
    def montant_ht_calcule(self):
        """RG-09 : somme stricte des lignes (quantite × prix_unitaire)."""
        return sum(Decimal(l.quantite) * l.prix_unitaire_devis for l in self.lignes.all())

    @property
    def tva_calcule(self):
        return Decimal(round(self.montant_ht_calcule * Decimal(settings.TVA_RATE), 2))

    @property
    def montant_ttc_calcule(self):
        return self.montant_ht_calcule + self.tva_calcule

    def recalculer_totaux(self):
        """Met à jour montant_ht et tva depuis les lignes (RG-09)."""
        self.montant_ht = self.montant_ht_calcule
        self.tva = self.tva_calcule

    def save(self, *args, **kwargs):
        self.recalculer_totaux()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.num_devis


class LigneDevis(models.Model):
    id = models.AutoField(primary_key=True)
    id_devis = models.ForeignKey(DevisProforma, on_delete=models.CASCADE, db_column="id_devis", related_name="lignes")
    id_produit = models.ForeignKey("catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_devis")
    quantite = models.IntegerField()
    prix_unitaire_devis = models.DecimalField(max_digits=15, decimal_places=2)

    class Meta:
        db_table = "LIGNE_DEVIS"
        constraints = [models.UniqueConstraint(fields=["id_devis", "id_produit"], name="uk_ligne_devis")]


class Commande(models.Model):
    STATUT = (("EN_ATTENTE", "En attente"), ("EN_PROD", "En production"), ("LIVREE", "Livrée"), ("ANNULEE", "Annulée"))

    id_commande = models.AutoField(primary_key=True)
    num_commande = models.CharField(max_length=50, unique=True)
    date_commande = models.DateField()
    statut_commande = models.CharField(max_length=30, choices=STATUT)
    id_client = models.ForeignKey("tiers.Client", on_delete=models.PROTECT, db_column="id_client", related_name="commandes")
    id_devis = models.OneToOneField(DevisProforma, on_delete=models.SET_NULL, db_column="id_devis", related_name="commande", null=True, blank=True)
    id_engagement = models.OneToOneField("budgets.EngagementBudget", on_delete=models.SET_NULL, db_column="id_engagement", related_name="commande", null=True, blank=True)

    class Meta:
        db_table = "COMMANDE"

    @property
    def montant_ht(self):
        return sum(Decimal(l.quantite_commandee) * l.prix_unitaire_facture for l in self.lignes.all())

    @property
    def tva(self):
        return Decimal(round(self.montant_ht * Decimal(settings.TVA_RATE), 2))

    @property
    def montant_ttc(self):
        return self.montant_ht + self.tva

    def est_publique(self):
        return self.id_client.est_public

    def _calculer_montant_ttc(self):
        """Calcule le montant TTC depuis les lignes en mémoire (pour instances non sauvegardées)."""
        try:
            return sum(Decimal(l.quantite_commandee) * l.prix_unitaire_facture for l in self.lignes.all())
        except ValueError:
            # Instance non sauvegardée, on ne peut pas accéder aux lignes
            return Decimal('0')

    @property
    def montant_ttc(self):
        """Retourne le montant TTC, gère le cas instance non sauvegardée."""
        if self.pk:
            return self._calculer_montant_ttc() + Decimal(round(self._calculer_montant_ttc() * Decimal(settings.TVA_RATE), 2))
        return Decimal('0')

    def verifier_lancement(self):
        """RG-05 : verrou de la commande publique d'État."""
        if not self.est_publique():
            return True, "Commande privée/comptoir : aucun visa requis."
        if not self.id_engagement:
            return False, "La commande publique doit être liée à un engagement budgétaire."
        if not self.id_engagement.est_approuve:
            return False, "Le visa du Contrôle Financier n'est pas approuvé."
        montant_ttc = self._calculer_montant_ttc()
        if montant_ttc > self.id_engagement.montant_engage:
            return False, "Le montant TTC dépasse le montant engagé par le Contrôle Financier."
        return True, "Visa conforme — lancement autorisé."

    def clean(self):
        super().clean()
        # RG-03 : blocage commande privée (solvabilité + plafond encours)
        if self.id_client and not self.est_publique() and self.id_client.type_client == "PRIVE":
            if not self.id_client.has_solvabilite():
                raise ValidationError("Le client privé doit avoir une fiche de solvabilité pour passer commande.")
            # Vérifier le statut de blocage même sans PK
            if self.id_client.solvabilite.statut_blocage == 1:
                raise ValidationError("Le client est bloqué, commande impossible.")
            # Ne valider le plafond que si la commande a un PK (lignes accessibles)
            if self.pk:
                montant_ttc = self._calculer_montant_ttc()
                if not self.id_client.solvabilite.authorize_encours(float(montant_ttc)):
                    raise ValidationError("Plafond d'encours dépassé.")
        # RG-05 : commande publique nécessite engagement approuvé pour passer en EN_PROD
        if self.statut_commande == "EN_PROD" and self.est_publique():
            ok, msg = self.verifier_lancement()
            if not ok:
                raise ValidationError(msg)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.num_commande


class LigneCommande(models.Model):
    id = models.AutoField(primary_key=True)
    id_commande = models.ForeignKey(Commande, on_delete=models.CASCADE, db_column="id_commande", related_name="lignes")
    id_produit = models.ForeignKey("catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_commande")
    quantite_commandee = models.IntegerField()
    prix_unitaire_facture = models.DecimalField(max_digits=15, decimal_places=2)

    class Meta:
        db_table = "LIGNE_COMMANDE"
        constraints = [models.UniqueConstraint(fields=["id_commande", "id_produit"], name="uk_ligne_commande")]


class Facture(models.Model):
    TYPE_FACTURATION = (("QUITTANCE", "Quittance"), ("VIREMENT_TRESOR", "Virement Trésor"))
    STATUT_PAIEMENT = (("NON_PAYEE", "Non payée"), ("PARTIEL", "Partielle"), ("PAYEE", "Payée"))

    id_facture = models.AutoField(primary_key=True)
    num_facture = models.CharField(max_length=50, unique=True)
    date_facture = models.DateTimeField()
    montant_ht = models.DecimalField(max_digits=15, decimal_places=2)
    tva = models.DecimalField(max_digits=15, decimal_places=2)
    type_facturation = models.CharField(max_length=30, choices=TYPE_FACTURATION)
    statut_paiement = models.CharField(max_length=30, choices=STATUT_PAIEMENT, default="NON_PAYEE")
    id_commande = models.OneToOneField(Commande, on_delete=models.SET_NULL, db_column="id_commande", related_name="facture", null=True, blank=True)
    id_client = models.ForeignKey("tiers.Client", on_delete=models.PROTECT, db_column="id_client", related_name="factures", null=True, blank=True)

    class Meta:
        db_table = "FACTURE"
        constraints = [
            models.CheckConstraint(
                # RG-07 : XOR — facture workflow (commande) XOR facture directe (client).
                check=models.Q(
                    models.Q(id_commande__isnull=False, id_client__isnull=True)
                    | models.Q(id_commande__isnull=True, id_client__isnull=False)
                ),
                name="ck_facture_xor",
            )
        ]

    @property
    def montant_ttc(self):
        return self.montant_ht + self.tva

    @property
    def montant_ht_calcule(self):
        """RG-09 : calculé depuis les lignes."""
        return sum(Decimal(l.quantite_facturee) * l.id_produit.prix_tarif for l in self.lignes.all())

    @property
    def tva_calcule(self):
        return Decimal(round(self.montant_ht_calcule * Decimal(settings.TVA_RATE), 2))

    def recalculer_totaux(self):
        """Met à jour montant_ht et tva depuis les lignes (RG-09)."""
        self.montant_ht = self.montant_ht_calcule
        self.tva = self.tva_calcule

    @property
    def montant_regle(self):
        return sum(r.montant_regle for r in self.reglements.all())

    @property
    def montant_restant(self):
        return self.montant_ttc - self.montant_regle

    @property
    def solde_restant(self):
        return self.montant_restant

    @property
    def est_payee(self):
        return self.statut_paiement == "PAYEE"

    @property
    def possecede_bon_livraison(self):
        for bl in self.bons_livraison.all():
            return True
        return False

    @property
    def bon_livraison(self):
        return self.bons_livraison.first()

    def maj_statut(self):
        regle = self.montant_regle
        if regle >= self.montant_ttc:
            self.statut_paiement = "PAYEE"
        elif regle > 0:
            self.statut_paiement = "PARTIEL"
        else:
            self.statut_paiement = "NON_PAYEE"
        self.save(update_fields=["statut_paiement"])
        return self.statut_paiement

    def clean(self):
        super().clean()
        # RG-08 : workflow comptoir direct - facture SIMPLE sans commande
        if self.id_client and self.id_client.type_client == "SIMPLE":
            if self.id_commande:
                raise ValidationError("Une facture comptoir (client SIMPLE) ne peut pas être liée à une commande.")
            if self.type_facturation != "QUITTANCE":
                raise ValidationError("Une facture comptoir doit être de type QUITTANCE.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.num_facture


class LigneFacture(models.Model):
    id = models.AutoField(primary_key=True)
    id_facture = models.ForeignKey(Facture, on_delete=models.CASCADE, db_column="id_facture", related_name="lignes")
    id_produit = models.ForeignKey("catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_facture")
    quantite_facturee = models.IntegerField()

    class Meta:
        db_table = "LIGNE_FACTURE"
        constraints = [models.UniqueConstraint(fields=["id_facture", "id_produit"], name="uk_ligne_facture")]


class Avoir(models.Model):
    id_avoir = models.AutoField(primary_key=True)
    num_avoir = models.CharField(max_length=50, unique=True)
    date_avoir = models.DateTimeField()
    motif = models.TextField()
    id_facture = models.ForeignKey(Facture, on_delete=models.PROTECT, db_column="id_facture", related_name="avoirs")

    class Meta:
        db_table = "AVOIR"

    @property
    def total_avoir(self):
        return sum(l.montant_avoir for l in self.lignes.all())

    def clean(self):
        super().clean()
        # RG-10 : montant total avoir <= montant TTC facture origine
        # Ne valider que si l'avoir a un PK (lignes accessibles)
        if self.pk and self.id_facture and self.total_avoir > self.id_facture.montant_ttc:
            raise ValidationError("Le montant total de l'avoir ne peut pas dépasser le montant TTC de la facture d'origine.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.num_avoir


class LigneAvoir(models.Model):
    id = models.AutoField(primary_key=True)
    id_avoir = models.ForeignKey(Avoir, on_delete=models.CASCADE, db_column="id_avoir", related_name="lignes")
    id_produit = models.ForeignKey("catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_avoir")
    quantite_retournee = models.IntegerField()
    montant_avoir = models.DecimalField(max_digits=15, decimal_places=2)

    class Meta:
        db_table = "LIGNE_AVOIR"
        constraints = [models.UniqueConstraint(fields=["id_avoir", "id_produit"], name="uk_ligne_avoir")]