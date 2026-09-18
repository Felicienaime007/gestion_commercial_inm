"""Outils API : fabrique de ModelSerializer + ViewSet homogènes pour tous les blocs."""

from rest_framework import filters, serializers, viewsets
from django_filters.rest_framework import DjangoFilterBackend

from apps.authentication.permissions import RequirePrivilege


def make_serializer(model, fields=None, extra_props=(), write_only=(), read_only=(), extra_kwargs=None):
    """Construit un ModelSerializer exposant d'éventuelles propriétés calculées.

    extra_props : noms d'attributs/propriétés du modèle exposés en lecture seule.
    """

    attrs = {}

    for prop in extra_props:
        def getter(self, obj, _prop=prop):
            return getattr(obj, _prop)
        getter.__name__ = f"get_{prop}"
        attrs[getter.__name__] = getter
        attrs[prop] = serializers.SerializerMethodField()

    meta_attrs = {
        "model": model,
        "fields": fields or "__all__",
        "read_only_fields": tuple(read_only) + tuple(extra_props),
    }
    if extra_kwargs:
        meta_attrs["extra_kwargs"] = extra_kwargs

    attrs["Meta"] = type("Meta", (), meta_attrs)

    return type(f"{model.__name__}Serializer", (serializers.ModelSerializer,), attrs)


def make_viewset(
    model,
    serializer,
    privilege=None,
    search=None,
    ordering=None,
    filter_fields=None,
):
    """Construit un ModelViewSet standard (CRUD + lecture) avec contrôle RBAC.

    privilege : dict {action|HTTP: code_action} ou "code_action" global.
    """

    viewset_ordering = ordering or (model._meta.pk.name,)

    class MetaViewSet(viewsets.ModelViewSet):
        queryset = model.objects.all()
        serializer_class = serializer
        permission_classes = [RequirePrivilege]
        action_privilege = {}
        pagination_class = None

        if search:
            search_fields = search
        if filter_fields:
            filterset_fields = filter_fields
        ordering = viewset_ordering
        ordering_fields = "__all__"
        filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]

    if privilege is not None:
        if isinstance(privilege, str):
            MetaViewSet.action_privilege = {"*": privilege}
        else:
            MetaViewSet.action_privilege = privilege

    return MetaViewSet