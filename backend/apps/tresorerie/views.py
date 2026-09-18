from django.http import FileResponse
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status

from .models import Quittance
from .api import QuittanceViewSet
from core.pdf_service import build_quittance_pdf


class QuittanceViewSetWithPDF(QuittanceViewSet):
    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        quittance = self.get_object()
        try:
            reglement = quittance.id_reglement
            facture = reglement.id_facture
            client = facture.id_client
            caisse = quittance.id_caisse
            buffer = build_quittance_pdf(quittance, reglement, facture, client, caisse)
            return FileResponse(buffer, as_attachment=True, filename=f"QUITTANCE_L{quittance.id_livre.numero_livre:04d}_F{quittance.num_feuille:02d}{quittance.attribut_volet}.pdf")
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)