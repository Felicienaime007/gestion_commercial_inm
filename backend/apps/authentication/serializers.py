from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Privilege, Role, Utilisateur, UtilisateurRole


class PrivilegeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Privilege
        fields = "__all__"


class RoleSerializer(serializers.ModelSerializer):
    privileges = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ["id_role", "libelle_role", "privileges"]

    def get_privileges(self, obj):
        privileges = Privilege.objects.filter(role_privileges__id_role=obj)
        return PrivilegeSerializer(privileges, many=True).data


class UtilisateurSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = Utilisateur
        fields = [
            "id_utilisateur",
            "matricule",
            "nom_complet",
            "identifiant",
            "statut_compte",
            "is_active",
            "roles",
        ]
        read_only_fields = ["id_utilisateur", "is_active", "roles"]

    def get_roles(self, obj):
        return RoleSerializer(obj.get_roles(), many=True).data


class UtilisateurCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    role_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False, default=[]
    )

    class Meta:
        model = Utilisateur
        fields = [
            "id_utilisateur",
            "matricule",
            "nom_complet",
            "identifiant",
            "password",
            "statut_compte",
            "role_ids",
        ]
        read_only_fields = ["id_utilisateur"]

    def create(self, validated_data):
        role_ids = validated_data.pop("role_ids", [])
        password = validated_data.pop("password")
        user = Utilisateur(**validated_data)
        user.set_password(password)
        user.save()
        for rid in role_ids:
            UtilisateurRole.objects.get_or_create(id_utilisateur=user, id_role_id=rid)
        return user

    def update(self, instance, validated_data):
        role_ids = validated_data.pop("role_ids", None)
        password = validated_data.pop("password", None)
        if password:
            instance.set_password(password)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if role_ids is not None:
            instance.utilisateur_roles.all().delete()
            for rid in role_ids:
                UtilisateurRole.objects.get_or_create(id_utilisateur=instance, id_role_id=rid)
        return instance


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Émission des JWT à partir du champ natif `identifiant`."""

    identifiant = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)
    username_field = "identifiant"

    def validate(self, attrs):
        identifiant = attrs.get("identifiant") or attrs.get("username")
        user = authenticate(
            request=self.context.get("request"),
            username=identifiant,
            password=attrs.get("password", ""),
        )
        if not user or not user.is_active:
            raise serializers.ValidationError("Identifiants invalides ou compte désactivé.")
        refresh = self.get_token(user)
        data = {"access": str(refresh.access_token), "refresh": str(refresh)}
        data["user"] = UtilisateurSerializer(user).data
        return data