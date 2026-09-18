from django.http import FileResponse
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status

from .models import BonLivraison
from .api import BonLivraisonViewSet
from core.pdf_service import build_bon_livraison_pdf


class BonLivraisonViewSetWithPDF(BonLivraisonViewSet):
    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        bl = self.get_object()
        try:
            lignes = bl.lignes.select_related("id_produit").all()
            client = bl.id_preparation.id_commande.id_client if bl.id_preparation else bl.id_facture.id_client if bl.id_facture else None
            commande = bl.id_preparation.id_commande if bl.id_preparation else bl.id_facture.id_commande if bl.id_facture else None
            buffer = build_bon_livraison_pdf(bl, lignes, client, commande)
            return FileResponse(buffer, as_attachment=True, filename=f"BL_{bl.num_bl}.pdf")
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)