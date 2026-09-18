from django.http import FileResponse
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status, viewsets

from .models import Avoir, Commande, DevisProforma, Facture
from .api import (
    DevisViewSet, CommandeViewSet, FactureViewSet, AvoirViewSet,
    DevisSerializer, CommandeSerializer, FactureSerializer, AvoirSerializer
)
from core.pdf_service import (
    build_devis_pdf,
    build_commande_pdf,
    build_facture_pdf,
    build_avoir_pdf,
)


class DevisViewSetWithPDF(DevisViewSet):
    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        devis = self.get_object()
        try:
            lignes = devis.lignes.select_related("id_produit").all()
            client = devis.id_client
            buffer = build_devis_pdf(devis, lignes, client)
            return FileResponse(buffer, as_attachment=True, filename=f"DEVIS_{devis.num_devis}.pdf")
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CommandeViewSetWithPDF(CommandeViewSet):
    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        commande = self.get_object()
        try:
            lignes = commande.lignes.select_related("id_produit").all()
            client = commande.id_client
            engagement = commande.id_engagement
            buffer = build_commande_pdf(commande, lignes, client, engagement)
            return FileResponse(buffer, as_attachment=True, filename=f"COMMANDE_{commande.num_commande}.pdf")
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FactureViewSetWithPDF(FactureViewSet):
    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        facture = self.get_object()
        try:
            lignes = facture.lignes.select_related("id_produit").all()
            client = facture.id_client
            commande = facture.id_commande
            reglements = facture.reglements.all()
            buffer = build_facture_pdf(facture, lignes, client, commande, reglements)
            return FileResponse(buffer, as_attachment=True, filename=f"FACTURE_{facture.num_facture}.pdf")
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AvoirViewSetWithPDF(AvoirViewSet):
    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        avoir = self.get_object()
        try:
            lignes = avoir.lignes.select_related("id_produit").all()
            facture = avoir.id_facture
            client = facture.id_client
            buffer = build_avoir_pdf(avoir, lignes, facture, client)
            return FileResponse(buffer, as_attachment=True, filename=f"AVOIR_{avoir.num_avoir}.pdf")
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)