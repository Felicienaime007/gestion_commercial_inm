from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models


class UtilisateurManager(BaseUserManager):
    def create_user(self, identifiant, matricule, nom_complet, password=None, **extra):
        if not identifiant:
            raise ValueError("L'identifiant est obligatoire")
        user = self.model(identifiant=identifiant, matricule=matricule, nom_complet=nom_complet, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, identifiant, matricule, nom_complet, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("statut_compte", 1)
        return self.create_user(identifiant, matricule, nom_complet, password, **extra)


class Utilisateur(AbstractBaseUser):
    """Bloc 7 — UTILISATEUR. Connexion par `identifiant` (pas de champ username)."""

    id_utilisateur = models.AutoField(primary_key=True)
    matricule = models.CharField(max_length=50, unique=True)
    nom_complet = models.CharField(max_length=150)
    identifiant = models.CharField(max_length=50, unique=True)
    password = models.CharField("mot de passe", max_length=255, db_column="mot_de_passe")
    # NUMBER(1) : 0 = désactivé, 1 = actif (BOOLEAN banni côté Oracle)
    statut_compte = models.SmallIntegerField(default=1, choices=((0, "Désactivé"), (1, "Actif")))

    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    objects = UtilisateurManager()
    USERNAME_FIELD = "identifiant"
    REQUIRED_FIELDS = ["matricule", "nom_complet"]

    class Meta:
        db_table = "UTILISATEUR"
        constraints = [
            models.CheckConstraint(
                check=models.Q(statut_compte__in=[0, 1]),
                name="ck_utilisateur_statut_compte",
            )
        ]

    def __str__(self):
        return f"{self.identifiant} ({self.nom_complet})"

    @property
    def is_active(self):
        return self.statut_compte == 1

    def has_module_perms(self, app_label):
        return self.is_superuser

    def has_perm(self, perm, obj=None):
        return self.is_superuser or self.has_privilege(perm)

    # ── RBAC ──────────────────────────────────────────────────────────────────
    def get_roles(self):
        return Role.objects.filter(utilisateur_roles__id_utilisateur=self)

    def get_privileges(self):
        role_ids = self.utilisateur_roles.values_list("id_role_id", flat=True)
        return Privilege.objects.filter(role_privileges__id_role__in=role_ids).distinct()

    def has_privilege(self, code_action: str) -> bool:
        code_action = (code_action or "").strip()
        if not code_action:
            return True  # privilège non exigé pour cette route
        return self.get_privileges().filter(code_action=code_action).exists()


class Role(models.Model):
    id_role = models.AutoField(primary_key=True)
    libelle_role = models.CharField(max_length=50, unique=True)

    class Meta:
        db_table = "ROLE"

    def __str__(self):
        return self.libelle_role


class Privilege(models.Model):
    id_privilege = models.AutoField(primary_key=True)
    code_action = models.CharField(max_length=100, unique=True)
    description = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "PRIVILEGE"

    def __str__(self):
        return self.code_action


class UtilisateurRole(models.Model):
    id = models.AutoField(primary_key=True)
    id_utilisateur = models.ForeignKey(
        Utilisateur, null=False, on_delete=models.CASCADE, related_name="utilisateur_roles", db_column="id_utilisateur"
    )
    id_role = models.ForeignKey(Role, null=False, on_delete=models.CASCADE, related_name="utilisateur_roles", db_column="id_role")

    class Meta:
        db_table = "UTILISATEUR_ROLE"
        constraints = [models.UniqueConstraint(fields=["id_utilisateur", "id_role"], name="uk_utilisateur_role")]


class RolePrivilege(models.Model):
    id = models.AutoField(primary_key=True)
    id_role = models.ForeignKey(Role, null=False, on_delete=models.CASCADE, related_name="role_privileges", db_column="id_role")
    id_privilege = models.ForeignKey(Privilege, null=False, on_delete=models.CASCADE, related_name="role_privileges", db_column="id_privilege")

    class Meta:
        db_table = "ROLE_PRIVILEGE"
        constraints = [models.UniqueConstraint(fields=["id_role", "id_privilege"], name="uk_role_privilege")]