from django.core.exceptions import ValidationError
from django.db import models


class PreparationCommande(models.Model):
    STATUT = (("PRETE", "Prête"), ("EN_COURS", "En cours de préparation"), ("ANNULEE", "Annulée"))

    id_preparation = models.AutoField(primary_key=True)
    date_prepa = models.DateTimeField()
    statut_prepa = models.CharField(max_length=30, choices=STATUT)
    id_commande = models.OneToOneField(
        "commercial.Commande", on_delete=models.PROTECT, db_column="id_commande", related_name="preparation"
    )

    class Meta:
        db_table = "PREPARATION_COMMANDE"

    def __str__(self):
        return f"Préparation {self.id_preparation} — {self.id_commande.num_commande}"


class LignePreparation(models.Model):
    id = models.AutoField(primary_key=True)
    id_preparation = models.ForeignKey(
        PreparationCommande, on_delete=models.CASCADE, db_column="id_preparation", related_name="lignes"
    )
    id_produit = models.ForeignKey(
        "catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_preparation"
    )
    quantite_preparee = models.IntegerField()
    numero_serie = models.CharField(max_length=50, unique=True, null=True, blank=True)

    class Meta:
        db_table = "LIGNE_PREPARATION"

    def clean(self):
        super().clean()
        # RG-12 : qte_preparee <= qte_commandee
        if self.id_preparation_id and self.id_produit_id:
            try:
                ligne_cmd = self.id_preparation.id_commande.lignes.get(id_produit=self.id_produit)
                if self.quantite_preparee > ligne_cmd.quantite_commandee:
                    raise ValidationError(
                        f"Quantité préparée ({self.quantite_preparee}) ne peut pas dépasser "
                        f"la quantité commandée ({ligne_cmd.quantite_commandee})."
                    )
            except self.id_preparation.id_commande.lignes.model.DoesNotExist:
                pass

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class BonLivraison(models.Model):
    id_livraison = models.AutoField(primary_key=True)
    num_bl = models.CharField(max_length=50, unique=True)
    date_livraison = models.DateTimeField()
    id_preparation = models.OneToOneField(
        PreparationCommande, on_delete=models.SET_NULL, db_column="id_preparation", related_name="bon_livraison", null=True, blank=True
    )
    id_facture = models.OneToOneField(
        "commercial.Facture", on_delete=models.SET_NULL, db_column="id_facture", related_name="bons_livraison", null=True, blank=True
    )

    class Meta:
        db_table = "BON_LIVRAISON"

    def __str__(self):
        return self.num_bl


class LigneLivraison(models.Model):
    id = models.AutoField(primary_key=True)
    id_livraison = models.ForeignKey(BonLivraison, on_delete=models.CASCADE, db_column="id_livraison", related_name="lignes")
    id_produit = models.ForeignKey(
        "catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_livraison"
    )
    quantite_livree = models.IntegerField()
    numero_serie_livre = models.CharField(max_length=50, unique=True, null=True)

    class Meta:
        db_table = "LIGNE_LIVRAISON"


class MouvementStock(models.Model):
    TYPE_MOUVEMENT = (
        ("RESERVATION", "Réservation"),
        ("LIBERATION", "Libération"),
        ("SORTIE", "Sortie / livraison"),
        ("ENTREE", "Entrée"),
    )

    id_mouvement = models.AutoField(primary_key=True)
    type_mouvement = models.CharField(max_length=30, choices=TYPE_MOUVEMENT)
    quantite_mouv = models.IntegerField()
    date_mouv = models.DateTimeField(auto_now_add=True)
    id_produit = models.ForeignKey(
        "catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="mouvements"
    )
    id_livraison = models.ForeignKey(
        BonLivraison, on_delete=models.SET_NULL, db_column="id_livraison", related_name="mouvements", null=True, blank=True
    )

    class Meta:
        db_table = "MOUVEMENT_STOCK"

    def __str__(self):
        return f"{self.get_type_mouvement_display()} +{self.quantite_mouv} ({self.id_produit.code_produit})"

    def clean(self):
        super().clean()
        # RG-14 : sortie de stock nécessite BL valide
        if self.type_mouvement == "SORTIE" and not self.id_livraison_id:
            raise ValidationError("Une sortie de stock (SORTIE) doit être liée à un Bon de Livraison (id_livraison).")
        if self.type_mouvement != "SORTIE" and self.id_livraison_id:
            raise ValidationError("Seul le type SORTIE peut être lié à un Bon de Livraison.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ReservationStock(models.Model):
    id_reservation = models.AutoField(primary_key=True)
    quantite_bloquee = models.IntegerField()
    date_limite = models.DateField()
    id_preparation = models.ForeignKey(
        PreparationCommande, on_delete=models.SET_NULL, db_column="id_preparation", related_name="reservations", null=True, blank=True
    )
    id_produit = models.ForeignKey(
        "catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="reservations"
    )

    class Meta:
        db_table = "RESERVATION_STOCK"

    def clean(self):
        super().clean()
        # RG-13 : vérification stock disponible avant réservation
        if self.id_preparation_id and self.id_produit_id:
            lignes_stock = self.id_produit.lignes_stock.all()
            total_disponible = sum(l.quantite_disponible for l in lignes_stock)
            if self.quantite_bloquee > total_disponible:
                raise ValidationError(
                    f"Stock disponible insuffisant ({total_disponible}) pour réserver {self.quantite_bloquee}."
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)