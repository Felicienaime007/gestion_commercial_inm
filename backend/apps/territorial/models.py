from django.db import models


class Province(models.Model):
    id_province = models.AutoField(primary_key=True)
    nom_province = models.CharField(max_length=100)

    class Meta:
        db_table = "PROVINCE"

    def __str__(self):
        return self.nom_province


class Region(models.Model):
    id_region = models.AutoField(primary_key=True)
    nom_region = models.CharField(max_length=100, unique=True)
    id_province = models.ForeignKey(Province, on_delete=models.PROTECT, db_column="id_province", related_name="regions")

    class Meta:
        db_table = "REGION"

    def __str__(self):
        return self.nom_region


class District(models.Model):
    id_district = models.AutoField(primary_key=True)
    nom_district = models.CharField(max_length=100)
    id_region = models.ForeignKey(Region, on_delete=models.PROTECT, db_column="id_region", related_name="districts")

    class Meta:
        db_table = "DISTRICT"

    def __str__(self):
        return self.nom_district


class Commune(models.Model):
    TYPE_COMMUNE = (("URBAINE", "Urbaine"), ("RURALE", "Rurale"))

    id_commune = models.AutoField(primary_key=True)
    nom_commune = models.CharField(max_length=100)
    type_commune = models.CharField(max_length=20, choices=TYPE_COMMUNE)
    id_district = models.ForeignKey(District, on_delete=models.PROTECT, db_column="id_district", related_name="communes")

    class Meta:
        db_table = "COMMUNE"

    def __str__(self):
        return self.nom_commune


class Fokontany(models.Model):
    id_fokontany = models.AutoField(primary_key=True)
    nom_fokontany = models.CharField(max_length=100)
    id_commune = models.ForeignKey(Commune, on_delete=models.PROTECT, db_column="id_commune", related_name="fokontany")

    class Meta:
        db_table = "FOKONTANY"

    def __str__(self):
        return self.nom_fokontany