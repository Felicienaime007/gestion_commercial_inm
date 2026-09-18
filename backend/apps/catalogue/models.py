from django.core.exceptions import ValidationError
from django.db import models


class CategorieProduit(models.Model):
    id_categorie = models.AutoField(primary_key=True)
    libelle_categorie = models.CharField(max_length=100)

    class Meta:
        db_table = "CATEGORIE_PRODUIT"

    def __str__(self):
        return self.libelle_categorie


class ConfigSerieDocument(models.Model):
    id_config = models.AutoField(primary_key=True)
    dernier_numero_valide = models.IntegerField(default=0)
    prefixe_courant = models.CharField(max_length=10, null=True, blank=True)

    class Meta:
        db_table = "CONFIG_SERIE_DOCUMENT"

    def __str__(self):
        return f"Série {self.prefixe_courant} (fin: {self.dernier_numero_valide})"


class ProduitFini(models.Model):
    id_produit = models.AutoField(primary_key=True)
    code_produit = models.CharField(max_length=50, unique=True)
    designation = models.CharField(max_length=150)
    prix_tarif = models.DecimalField(max_digits=15, decimal_places=2)
    id_categorie = models.ForeignKey(CategorieProduit, on_delete=models.PROTECT, db_column="id_categorie", related_name="produits")
    id_config = models.OneToOneField(ConfigSerieDocument, on_delete=models.SET_NULL, db_column="id_config", related_name="produit", null=True, blank=True)

    class Meta:
        db_table = "PRODUIT_FINI"

    def __str__(self):
        return f"{self.code_produit} — {self.designation}"


class LotLancementSerie(models.Model):
    STATUT_PROD = (("PLANIFIE", "Planifié"), ("EN_COURS", "En cours"), ("TERMINE", "Terminé"), ("ANNULE", "Annulé"))

    id_lot = models.AutoField(primary_key=True)
    num_lot = models.CharField(max_length=50, unique=True)
    prefixe_serie = models.CharField(max_length=10, null=True, blank=True)
    num_debut = models.IntegerField()
    num_fin = models.IntegerField()
    quantite_lancee = models.IntegerField()
    date_lancement = models.DateTimeField()
    statut_prod = models.CharField(max_length=30, choices=STATUT_PROD)
    id_config = models.ForeignKey(ConfigSerieDocument, on_delete=models.PROTECT, db_column="id_config", related_name="lots")
    id_produit = models.ForeignKey(ProduitFini, on_delete=models.PROTECT, db_column="id_produit", related_name="lots")
    id_preparation = models.ForeignKey("logistique.PreparationCommande", on_delete=models.SET_NULL, db_column="id_preparation", related_name="lots", null=True, blank=True)

    class Meta:
        db_table = "LOT_LANCEMENT_SERIE"

    def __str__(self):
        return self.num_lot

    def clean(self):
        super().clean()
        if self.id_produit_id and self.prefixe_serie and self.num_debut and self.num_fin:
            if self.num_debut > self.num_fin:
                raise ValidationError("num_debut doit être inférieur ou égal à num_fin")
            qs = LotLancementSerie.objects.filter(
                id_produit=self.id_produit,
                prefixe_serie=self.prefixe_serie
            ).exclude(pk=self.pk)
            for lot in qs:
                if not (self.num_fin < lot.num_debut or self.num_debut > lot.num_fin):
                    raise ValidationError(
                        f"Chevauchement de série détecté avec le lot {lot.num_lot} "
                        f"[{lot.num_debut}–{lot.num_fin}]"
                    )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)