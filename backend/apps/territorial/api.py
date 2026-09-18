from core.api_utils import make_serializer, make_viewset

from .models import Commune, District, Fokontany, Province, Region

ProvinceSerializer = make_serializer(Province)
RegionSerializer = make_serializer(Region)
DistrictSerializer = make_serializer(District)
CommuneSerializer = make_serializer(Commune)
FokontanySerializer = make_serializer(Fokontany)

ProvinceViewSet = make_viewset(Province, ProvinceSerializer, privilege="GESTION_TERRITORIAL", search=["nom_province"])
RegionViewSet = make_viewset(
    Region, RegionSerializer, privilege="GESTION_TERRITORIAL", search=["nom_region"], filter_fields=["id_province"]
)
DistrictViewSet = make_viewset(
    District, DistrictSerializer, privilege="GESTION_TERRITORIAL", search=["nom_district"], filter_fields=["id_region"]
)
CommuneViewSet = make_viewset(
    Commune, CommuneSerializer, privilege="GESTION_TERRITORIAL", search=["nom_commune"], filter_fields=["id_district"]
)
FokontanyViewSet = make_viewset(
    Fokontany, FokontanySerializer, privilege="GESTION_TERRITORIAL", search=["nom_fokontany"], filter_fields=["id_commune"]
)