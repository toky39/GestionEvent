from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch, cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from django.http import HttpResponse
from io import BytesIO
from .qr_service import generate_qr_bytes
from django.conf import settings


def generate_ticket_pdf(reservation):
    """Générer un PDF du billet d'entrée avec QR code"""
    buffer = BytesIO()
    
    # Créer le document PDF
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    # Ajouter les titres et informations
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=30,
        alignment=1  # Center
    )
    
    normal_style = styles['Normal']
    
    # En-tête
    elements.append(Paragraph("🎫 BILLET D'ENTRÉE", title_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Infos de l'événement
    event_info = [
        ['ÉVÉNEMENT:', reservation.ticket.event.title],
        ['CATÉGORIE:', reservation.ticket.category],
        ['DATE:', reservation.ticket.event.date.strftime('%d/%m/%Y %H:%M')],
        ['LIEU:', reservation.ticket.event.location],
    ]
    
    event_table = Table(event_info, colWidths=[2*inch, 4*inch])
    event_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e8f4f8')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(event_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Infos du participant
    participant_info = [
        ['NOM:', reservation.user.get_full_name() or reservation.user.username],
        ['EMAIL:', reservation.user.email],
        ['QUANTITÉ:', str(reservation.quantity) + ' billet(s)'],
        ['TOTAL:', f'{reservation.total_amount}€'],
    ]
    
    participant_table = Table(participant_info, colWidths=[2*inch, 4*inch])
    participant_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(participant_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # QR Code
    try:
        qr_data = f"RES-{reservation.id}-{reservation.user.email}"
        qr_bytes = generate_qr_bytes(qr_data)
        
        qr_buffer = BytesIO(qr_bytes)
        qr_image = Image(qr_buffer, width=2*inch, height=2*inch)
        
        elements.append(Paragraph("Code d'accès:", styles['Heading3']))
        elements.append(qr_image)
    except:
        elements.append(Paragraph("QR Code: Non disponible", styles['Normal']))
    
    elements.append(Spacer(1, 0.2*inch))
    
    # ID de réservation
    elements.append(Paragraph(f"ID Réservation: {reservation.id}", ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.gray,
        alignment=1
    )))
    
    # Générer le PDF
    doc.build(elements)
    
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="billet_{reservation.id}.pdf"'
    return response