from django.db import models
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


class MagasinDepot(models.Model):
    id_magasin = models.AutoField(primary_key=True)
    nom_magasin = models.CharField(max_length=100)
    code_depot = models.CharField(max_length=20, unique=True)

    class Meta:
        db_table = "MAGASIN_DEPOT"

    def __str__(self):
        return f"{self.code_depot} — {self.nom_magasin}"


class Emplacement(models.Model):
    id_emplacement = models.AutoField(primary_key=True)
    code_allee = models.CharField(max_length=10)
    code_etagere = models.CharField(max_length=10)
    id_magasin = models.ForeignKey(MagasinDepot, on_delete=models.CASCADE, db_column="id_magasin", related_name="emplacements")

    class Meta:
        db_table = "EMPLACEMENT"

    def __str__(self):
        return f"{self.id_magasin.code_depot}/{self.code_allee}-{self.code_etagere}"


class LigneStock(models.Model):
    id = models.AutoField(primary_key=True)
    id_emplacement = models.ForeignKey(Emplacement, on_delete=models.CASCADE, db_column="id_emplacement", related_name="lignes_stock")
    id_produit = models.ForeignKey(
        "catalogue.ProduitFini", on_delete=models.PROTECT, db_column="id_produit", related_name="lignes_stock"
    )
    quantite_physique = models.IntegerField(default=0)
    quantite_reservee = models.IntegerField(default=0)

    class Meta:
        db_table = "LIGNE_STOCK"
        constraints = [models.UniqueConstraint(fields=["id_emplacement", "id_produit"], name="uk_ligne_stock")]

    @property
    def quantite_disponible(self):
        return self.quantite_physique - self.quantite_reservee

    def __str__(self):
        return f"{self.id_produit.code_produit} @ {self.id_emplacement} (disp {self.quantite_disponible})"


# RG-13 : Signaux pour incrémenter/décrémenter quantite_reservee automatiquement
@receiver(post_save, sender="logistique.ReservationStock")
def update_stock_on_reservation(sender, instance, created, **kwargs):
    """Incrémente quantite_reservee à la création d'une réservation."""
    if created:
        quantite_a_reserver = instance.quantite_bloquee
        lignes = LigneStock.objects.filter(id_produit=instance.id_produit)
        for ligne in lignes:
            if quantite_a_reserver <= 0:
                break
            dispo = ligne.quantite_physique - ligne.quantite_reservee
            if dispo > 0:
                a_reserver = min(quantite_a_reserver, dispo)
                ligne.quantite_reservee += a_reserver
                quantite_a_reserver -= a_reserver
                ligne.save(update_fields=["quantite_reservee"])


@receiver(post_delete, sender="logistique.ReservationStock")
def release_stock_on_reservation_delete(sender, instance, **kwargs):
    """Libère quantite_reservee à la suppression d'une réservation."""
    quantite_a_liberer = instance.quantite_bloquee
    lignes = LigneStock.objects.filter(id_produit=instance.id_produit)
    for ligne in lignes:
        if quantite_a_liberer <= 0:
            break
        if ligne.quantite_reservee > 0:
            libere = min(quantite_a_liberer, ligne.quantite_reservee)
            ligne.quantite_reservee -= libere
            quantite_a_liberer -= libere
            ligne.save(update_fields=["quantite_reservee"])