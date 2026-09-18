"""Contrôle d'accès RBAC.

Règle (RG-17 du CDCF / §9.3) : toute route de modification (POST/PUT/PATCH/DELETE)
exige le privilège `code_action` déclaré par la vue. Les routes de lecture
exigent uniquement une authentification. Échec fermé : une route d'écriture sans
`action_privilege` déclaré renvoie une erreur 403.
"""

from rest_framework.permissions import BasePermission, IsAuthenticated

READ_ACTIONS = {"list", "retrieve", "options"}


class RequirePrivilege(IsAuthenticated):
    """Vérifie que l'utilisateur possède le privilège `code_action` de l'action."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        action = getattr(view, "action", None)
        mapped = getattr(view, "action_privilege", None)
        if isinstance(mapped, dict):
            code = mapped.get(action) or mapped.get(request.method.upper()) or mapped.get("*")
        else:
            code = mapped
        if action in READ_ACTIONS or request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        # Écriture : le privilège est obligatoire (échec fermé).
        if not code:
            return False
        return request.user.has_privilege(code)


class IsSuperUser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_superuser)