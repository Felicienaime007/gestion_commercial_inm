import json

from django.db import models


class AuditTrail(models.Model):
    """Journalisation immuable RG-18 — écriture seule (aucun update/delete via API)."""

    TYPE_ACTION = (
        ("CREATE", "Création"),
        ("UPDATE", "Modification"),
        ("DELETE", "Suppression"),
        ("VALIDATION", "Validation"),
        ("ANNULATION", "Annulation"),
        ("AUTH", "Authentification"),
        ("PDF", "Génération PDF"),
    )

    id_audit = models.AutoField(primary_key=True)
    table_audit = models.CharField(max_length=100, db_index=True)
    action = models.CharField(max_length=20, choices=TYPE_ACTION)
    id_entite = models.CharField(max_length=100, null=True, blank=True)
    ancienne_valeur = models.JSONField(default=dict, null=True, blank=True)
    nouvelle_valeur = models.JSONField(default=dict, null=True, blank=True)
    auteur = models.CharField(max_length=100, null=True, blank=True)
    date_audit = models.DateTimeField(auto_now_add=True)
    details = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "AUDIT_TRAIL"
        ordering = ["-date_audit"]

    def __str__(self):
        return f"[{self.action}] {self.table_audit} (id {self.id_entite}) par {self.auteur}"


def audit(action, table, id_entite, auteur, ancienne_valeur=None, nouvelle_valeur=None, details=None):
    """Enregistre une entrée de journal (helper utilisé par les services)."""
    normalise = lambda v: v if isinstance(v, (dict, list)) else json.loads(json.dumps(v, default=str))
    return AuditTrail.objects.create(
        action=action,
        table_audit=table,
        id_entite=str(id_entite),
        auteur=auteur,
        ancienne_valeur=normalise(ancienne_valeur) if ancienne_valeur else None,
        nouvelle_valeur=normalise(nouvelle_valeur) if nouvelle_valeur else None,
        details=details,
    )