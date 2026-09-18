"""Service de génération PDF pour documents commerciaux SIGCC (ReportLab)."""

from decimal import Decimal
from io import BytesIO
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY


A4_W, A4_H = A4
MARGIN = 2 * cm


def _styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle(name="TitleINM", fontName="Helvetica-Bold", fontSize=16, alignment=TA_CENTER, spaceAfter=6, textColor=colors.HexColor("#1B3A5C")))
    s.add(ParagraphStyle(name="SubTitleINM", fontName="Helvetica-Bold", fontSize=12, alignment=TA_CENTER, spaceAfter=4, textColor=colors.HexColor("#2E6DA4")))
    s.add(ParagraphStyle(name="HeaderInfo", fontName="Helvetica", fontSize=9, alignment=TA_LEFT, leading=12))
    s.add(ParagraphStyle(name="HeaderInfoRight", fontName="Helvetica", fontSize=9, alignment=TA_RIGHT, leading=12))
    s.add(ParagraphStyle(name="TableHead", fontName="Helvetica-Bold", fontSize=8, alignment=TA_CENTER, textColor=colors.white))
    s.add(ParagraphStyle(name="TableCell", fontName="Helvetica", fontSize=8, alignment=TA_LEFT))
    s.add(ParagraphStyle(name="TableCellNum", fontName="Helvetica", fontSize=8, alignment=TA_RIGHT))
    s.add(ParagraphStyle(name="TableCellCenter", fontName="Helvetica", fontSize=8, alignment=TA_CENTER))
    s.add(ParagraphStyle(name="FooterNote", fontName="Helvetica-Oblique", fontSize=7, alignment=TA_CENTER, textColor=colors.grey, leading=10))
    s.add(ParagraphStyle(name="TotalLabel", fontName="Helvetica-Bold", fontSize=9, alignment=TA_RIGHT))
    s.add(ParagraphStyle(name="TotalValue", fontName="Helvetica-Bold", fontSize=9, alignment=TA_RIGHT))
    return s


STYLES = _styles()


def _money(v):
    return f"{Decimal(v):,.2f}".replace(",", " ").replace(".", ",") + " Ar"


def _header_table(doc_type, numero, date, client_nom, client_adresse):
    if isinstance(date, str):
        date_str = date
    else:
        date_str = date.strftime("%d/%m/%Y")
    data = [
        [Paragraph(f"IMBRIMERIE NATIONALE DE MADAGASCAR", STYLES["TitleINM"]), ""],
        [Paragraph(f"{doc_type} N° {numero}", STYLES["SubTitleINM"]), ""],
        [Paragraph(f"Antananarivo, le {date_str}", STYLES["HeaderInfoRight"]), ""],
    ]
    t = Table(data, colWidths=[A4_W - 2 * MARGIN - 2, 2])
    t.setStyle(TableStyle([
        ("SPAN", (0, 0), (1, 0)),
        ("SPAN", (0, 1), (1, 1)),
        ("ALIGN", (0, 2), (0, 2), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def _client_block(client_nom, client_adresse, client_cin_nif, client_type):
    lines = [
        Paragraph(f"<b>Client :</b> {client_nom}", STYLES["HeaderInfo"]),
    ]
    if client_adresse:
        lines.append(Paragraph(f"<b>Adresse :</b> {client_adresse}", STYLES["HeaderInfo"]))
    if client_cin_nif:
        lines.append(Paragraph(f"<b>CIN/NIF :</b> {client_cin_nif}", STYLES["HeaderInfo"]))
    lines.append(Paragraph(f"<b>Type :</b> {client_type}", STYLES["HeaderInfo"]))
    return lines


def _items_table(items, col_specs):
    """items: list of dicts with keys matching col_specs"""
    header = [Paragraph(c["label"], STYLES["TableHead"]) for c in col_specs]
    rows = [header]
    for it in items:
        row = []
        for c in col_specs:
            val = it.get(c["key"], "")
            style = STYLES.get(c.get("style", "TableCell"), STYLES["TableCell"])
            row.append(Paragraph(str(val), style))
        rows.append(row)
    col_widths = [c["width"] for c in col_specs]
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B3A5C")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F7FC")]),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


def _totals_table(montant_ht, tva, montant_ttc, remise=0, acompte=0):
    data = [
        ["", Paragraph("SOUS-TOTAL HT", STYLES["TotalLabel"]), Paragraph(_money(montant_ht), STYLES["TotalValue"])],
        ["", Paragraph(f"TVA (20%)", STYLES["TotalLabel"]), Paragraph(_money(tva), STYLES["TotalValue"])],
    ]
    if remise:
        data.append(["", Paragraph("REMISE", STYLES["TotalLabel"]), Paragraph(f"- {_money(remise)}", STYLES["TotalValue"])])
    data.append(["", Paragraph("TOTAL TTC", STYLES["TotalLabel"]), Paragraph(_money(montant_ttc), STYLES["TotalValue"])])
    if acompte:
        data.append(["", Paragraph("ACOMPTE VERSÉ", STYLES["TotalLabel"]), Paragraph(f"- {_money(acompte)}", STYLES["TotalValue"])])
        data.append(["", Paragraph("RESTE À PAYER", STYLES["TotalLabel"]), Paragraph(_money(montant_ttc - acompte), STYLES["TotalValue"])])
    col_widths = [A4_W - 2 * MARGIN - 12 * cm, 6 * cm, 6 * cm]
    t = Table(data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (1, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LINEABOVE", (1, -1), (-1, -1), 1, colors.HexColor("#1B3A5C")),
    ]))
    return t


def _footer():
    return Paragraph(
        "Imprimerie Nationale de Madagascar — Siège social : Antananarivo — "
        "Tel: +261 20 22 234 56 — Email: contact@inm.mg — NIF: 1234567890",
        STYLES["FooterNote"]
    )


def build_devis_pdf(devis, lignes, client, organisme=None):
    """Génère le PDF d'un Devis Proforma."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN)
    story = []

    story.append(_header_table("DEVIS PROFORMA", devis.num_devis, devis.date_devis.strftime("%d/%m/%Y"),
                               client.nom_client, client.adresse or ""))
    story.append(Spacer(1, 6))

    for line in _client_block(client.nom_client, client.adresse, client.cin_ou_nif, client.type_client):
        story.append(line)
    story.append(Spacer(1, 8))

    col_specs = [
        {"label": "N°", "key": "idx", "width": 1 * cm, "style": "TableCellCenter"},
        {"label": "Désignation", "key": "designation", "width": 8 * cm},
        {"label": "Qté", "key": "quantite", "width": 1.5 * cm, "style": "TableCellCenter"},
        {"label": "Prix U. HT", "key": "prix_unitaire", "width": 3 * cm, "style": "TableCellNum"},
        {"label": "Total HT", "key": "total_ht", "width": 3 * cm, "style": "TableCellNum"},
    ]
    items = []
    for i, l in enumerate(lignes, 1):
        items.append({
            "idx": i,
            "designation": l.id_produit.designation,
            "quantite": l.quantite,
            "prix_unitaire": _money(l.prix_unitaire_devis),
            "total_ht": _money(Decimal(l.quantite) * l.prix_unitaire_devis),
        })
    story.append(_items_table(items, col_specs))
    story.append(Spacer(1, 10))

    montant_ht = sum(Decimal(l.quantite) * l.prix_unitaire_devis for l in lignes)
    tva = montant_ht * Decimal("0.20")
    montant_ttc = montant_ht + tva
    story.append(_totals_table(montant_ht, tva, montant_ttc))
    story.append(Spacer(1, 15))

    story.append(Paragraph(f"Validité : {devis.validite_jours} jours", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 20))
    story.append(_footer())

    doc.build(story)
    buffer.seek(0)
    return buffer


def build_commande_pdf(commande, lignes, client, engagement=None):
    """Génère le PDF d'une Commande."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN)
    story = []

    story.append(_header_table("COMMANDE", commande.num_commande, commande.date_commande.strftime("%d/%m/%Y"),
                               client.nom_client, client.adresse or ""))
    story.append(Spacer(1, 6))

    for line in _client_block(client.nom_client, client.adresse, client.cin_ou_nif, client.type_client):
        story.append(line)
    if engagement:
        story.append(Paragraph(f"<b>Engagement CF :</b> {engagement.num_engagement_cf} ({_money(engagement.montant_engage)})", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 8))

    col_specs = [
        {"label": "N°", "key": "idx", "width": 1 * cm, "style": "TableCellCenter"},
        {"label": "Désignation", "key": "designation", "width": 8 * cm},
        {"label": "Qté", "key": "quantite", "width": 1.5 * cm, "style": "TableCellCenter"},
        {"label": "Prix U. HT", "key": "prix_unitaire", "width": 3 * cm, "style": "TableCellNum"},
        {"label": "Total HT", "key": "total_ht", "width": 3 * cm, "style": "TableCellNum"},
    ]
    items = []
    for i, l in enumerate(lignes, 1):
        items.append({
            "idx": i,
            "designation": l.id_produit.designation,
            "quantite": l.quantite_commandee,
            "prix_unitaire": _money(l.prix_unitaire_facture),
            "total_ht": _money(Decimal(l.quantite_commandee) * l.prix_unitaire_facture),
        })
    story.append(_items_table(items, col_specs))
    story.append(Spacer(1, 10))

    montant_ht = sum(Decimal(l.quantite_commandee) * l.prix_unitaire_facture for l in lignes)
    tva = montant_ht * Decimal("0.20")
    montant_ttc = montant_ht + tva
    story.append(_totals_table(montant_ht, tva, montant_ttc))
    story.append(Spacer(1, 15))
    story.append(_footer())

    doc.build(story)
    buffer.seek(0)
    return buffer


def build_facture_pdf(facture, lignes, client, commande=None, reglements=None):
    """Génère le PDF d'une Facture."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN)
    story = []

    doc_type = "FACTURE" + (" (QUITTANCE)" if facture.type_facturation == "QUITTANCE" else " (VIREMENT TRÉSOR)")
    story.append(_header_table(doc_type, facture.num_facture, facture.date_facture.strftime("%d/%m/%Y %H:%M"),
                               client.nom_client, client.adresse or ""))
    story.append(Spacer(1, 6))

    for line in _client_block(client.nom_client, client.adresse, client.cin_ou_nif, client.type_client):
        story.append(line)
    if commande:
        story.append(Paragraph(f"<b>Commande :</b> {commande.num_commande}", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 8))

    col_specs = [
        {"label": "N°", "key": "idx", "width": 1 * cm, "style": "TableCellCenter"},
        {"label": "Désignation", "key": "designation", "width": 8 * cm},
        {"label": "Qté", "key": "quantite", "width": 1.5 * cm, "style": "TableCellCenter"},
        {"label": "Prix U. HT", "key": "prix_unitaire", "width": 3 * cm, "style": "TableCellNum"},
        {"label": "Total HT", "key": "total_ht", "width": 3 * cm, "style": "TableCellNum"},
    ]
    items = []
    for i, l in enumerate(lignes, 1):
        items.append({
            "idx": i,
            "designation": l.id_produit.designation,
            "quantite": l.quantite_facturee,
            "prix_unitaire": _money(facture.montant_ht / sum(ll.quantite_facturee for ll in lignes) if sum(ll.quantite_facturee for ll in lignes) else 1),
            "total_ht": _money(Decimal(l.quantite_facturee) * (facture.montant_ht / sum(ll.quantite_facturee for ll in lignes) if sum(ll.quantite_facturee for ll in lignes) else 1)),
        })
    story.append(_items_table(items, col_specs))
    story.append(Spacer(1, 10))

    montant_ht = facture.montant_ht
    tva = facture.tva
    montant_ttc = facture.montant_ttc
    montant_regle = sum(r.montant_regle for r in (reglements or []))
    story.append(_totals_table(montant_ht, tva, montant_ttc, acompte=montant_regle))
    story.append(Spacer(1, 15))

    if facture.type_facturation == "QUITTANCE":
        story.append(Paragraph("<b>Mode de règlement :</b> Espèces / Quittance SFC", STYLES["HeaderInfo"]))
    else:
        story.append(Paragraph("<b>Mode de règlement :</b> Virement Trésor Public", STYLES["HeaderInfo"]))

    story.append(Spacer(1, 20))
    story.append(_footer())

    doc.build(story)
    buffer.seek(0)
    return buffer


def build_bon_livraison_pdf(bl, lignes, client, commande=None):
    """Génère le PDF d'un Bon de Livraison."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN)
    story = []

    story.append(_header_table("BON DE LIVRAISON", bl.num_bl, bl.date_livraison.strftime("%d/%m/%Y %H:%M"),
                               client.nom_client, client.adresse or ""))
    story.append(Spacer(1, 6))

    for line in _client_block(client.nom_client, client.adresse, client.cin_ou_nif, client.type_client):
        story.append(line)
    if commande:
        story.append(Paragraph(f"<b>Commande :</b> {commande.num_commande}", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 8))

    col_specs = [
        {"label": "N°", "key": "idx", "width": 1 * cm, "style": "TableCellCenter"},
        {"label": "Désignation", "key": "designation", "width": 7 * cm},
        {"label": "Qté commandée", "key": "qte_cmd", "width": 2.5 * cm, "style": "TableCellCenter"},
        {"label": "Qté livrée", "key": "qte_liv", "width": 2.5 * cm, "style": "TableCellCenter"},
        {"label": "N° Série", "key": "serie", "width": 3 * cm, "style": "TableCellCenter"},
    ]
    items = []
    for i, l in enumerate(lignes, 1):
        items.append({
            "idx": i,
            "designation": l.id_produit.designation,
            "qte_cmd": l.quantite_livree,
            "qte_liv": l.quantite_livree,
            "serie": l.numero_serie_livre or "—",
        })
    story.append(_items_table(items, col_specs))
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>Signature destinataire :</b> ____________________________", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>Cachet :</b>", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 20))
    story.append(_footer())

    doc.build(story)
    buffer.seek(0)
    return buffer


def build_avoir_pdf(avoir, lignes, facture, client):
    """Génère le PDF d'un Avoir."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN)
    story = []

    story.append(_header_table("AVOIR", avoir.num_avoir, avoir.date_avoir.strftime("%d/%m/%Y"),
                               client.nom_client, client.adresse or ""))
    story.append(Spacer(1, 6))

    for line in _client_block(client.nom_client, client.adresse, client.cin_ou_nif, client.type_client):
        story.append(line)
    story.append(Paragraph(f"<b>Facture concernée :</b> {facture.num_facture}", STYLES["HeaderInfo"]))
    story.append(Paragraph(f"<b>Motif :</b> {avoir.motif}", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 8))

    col_specs = [
        {"label": "N°", "key": "idx", "width": 1 * cm, "style": "TableCellCenter"},
        {"label": "Désignation", "key": "designation", "width": 8 * cm},
        {"label": "Qté retournée", "key": "qte", "width": 2.5 * cm, "style": "TableCellCenter"},
        {"label": "Montant avoir", "key": "mt", "width": 3.5 * cm, "style": "TableCellNum"},
    ]
    items = []
    for i, l in enumerate(lignes, 1):
        items.append({
            "idx": i,
            "designation": l.id_produit.designation,
            "qte": l.quantite_retournee,
            "mt": _money(l.montant_avoir),
        })
    story.append(_items_table(items, col_specs))
    story.append(Spacer(1, 10))

    total_avoir = sum(l.montant_avoir for l in lignes)
    story.append(_totals_table(Decimal("0"), Decimal("0"), total_avoir))
    story.append(Spacer(1, 20))
    story.append(_footer())

    doc.build(story)
    buffer.seek(0)
    return buffer


def build_quittance_pdf(quittance, reglement, facture, client, caisse):
    """Génère le PDF d'une Quittance (matrice SFC 5 volets)."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN)
    story = []

    story.append(_header_table("QUITTANCE SFC", f"L{quittance.id_livre.numero_livre:04d}-F{quittance.num_feuille:02d}{quittance.attribut_volet}",
                               quittance.date_emission.strftime("%d/%m/%Y %H:%M"),
                               client.nom_client, client.adresse or ""))
    story.append(Spacer(1, 6))

    for line in _client_block(client.nom_client, client.adresse, client.cin_ou_nif, client.type_client):
        story.append(line)
    story.append(Paragraph(f"<b>Caisse :</b> {caisse.libelle_caisse} ({caisse.code_caisse})", STYLES["HeaderInfo"]))
    story.append(Paragraph(f"<b>Facture :</b> {facture.num_facture}", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 8))

    col_specs = [
        {"label": "Désignation", "key": "label", "width": 10 * cm},
        {"label": "Montant", "key": "montant", "width": 5 * cm, "style": "TableCellNum"},
    ]
    items = [
        {"label": f"Règlement facture {facture.num_facture}", "montant": _money(reglement.montant_regle)},
    ]
    story.append(_items_table(items, col_specs))
    story.append(Spacer(1, 10))

    story.append(_totals_table(Decimal("0"), Decimal("0"), reglement.montant_regle))
    story.append(Spacer(1, 20))

    story.append(Paragraph("<b>Caissier :</b> ____________________________    <b>Client :</b> ____________________________", STYLES["HeaderInfo"]))
    story.append(Spacer(1, 10))
    story.append(_footer())

    doc.build(story)
    buffer.seek(0)
    return buffer