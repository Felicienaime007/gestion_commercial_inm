from django.db import models


class Recouvrement(models.Model):
    STATUT = (("EN_COURS", "En cours"), ("CLOTURE", "Clôturé"))

    id_recouvrement = models.AutoField(primary_key=True)
    num_dossier = models.CharField(max_length=50, unique=True)
    date_relance = models.DateField()
    niveau_relance = models.IntegerField()
    statut_dossier = models.CharField(max_length=20, choices=STATUT)

    class Meta:
        db_table = "RECOUVREMENT"

    @property
    def total_a_recouvrer(self):
        return sum(l.montant_a_recouvrer for l in self.lignes.all())

    def __str__(self):
        return self.num_dossier


class LigneRecouvrement(models.Model):
    id = models.AutoField(primary_key=True)
    id_recouvrement = models.ForeignKey(
        Recouvrement, on_delete=models.CASCADE, db_column="id_recouvrement", related_name="lignes"
    )
    id_facture = models.ForeignKey(
        "commercial.Facture", on_delete=models.PROTECT, db_column="id_facture", related_name="recouvrements"
    )
    montant_a_recouvrer = models.DecimalField(max_digits=15, decimal_places=2)

    class Meta:
        db_table = "LIGNE_RECOUVREMENT"
        constraints = [models.UniqueConstraint(fields=["id_recouvrement", "id_facture"], name="uk_ligne_recouvrement")]