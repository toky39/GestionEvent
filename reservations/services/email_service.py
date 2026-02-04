import os
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings


def send_reservation_confirmation(reservation, pdf_file=None):
    """
    Envoyer un email de confirmation avec le billet
    """
    context = {
        'user': reservation.user,
        'event': reservation.ticket.event,
        'reservation': reservation,
        'ticket': reservation.ticket,
        'date': reservation.created_at,
    }
    
    # Créer le contenu HTML
    try:
        html_message = render_to_string('emails/reservation_confirmation.html', context)
    except:
        html_message = f"<p>Votre réservation pour {reservation.ticket.event.title} a été confirmée!</p>"
    
    email = EmailMessage(
        subject=f"Confirmation de réservation - {reservation.ticket.event.title}",
        body=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL or "noreply@eventplatform.com",
        to=[reservation.user.email],
    )
    email.content_subtype = "html"
    
    # Ajouter le PDF si disponible
    if pdf_file:
        try:
            email.attach(f"billet_{reservation.id}.pdf", pdf_file.getvalue(), "application/pdf")
        except:
            pass
    
    try:
        email.send(fail_silently=False)
        return True
    except Exception as e:
        print(f"Erreur lors de l'envoi d'email: {e}")
        return False


def send_event_reminder(event_id):
    """
    Envoyer un rappel aux participants
    """
    from reservations.models import Reservation
    from events.models import Event
    
    event = Event.objects.get(id=event_id)
    reservations = Reservation.objects.filter(ticket__event=event, status='PAID')
    
    for reservation in reservations:
        context = {
            'user': reservation.user,
            'event': event,
        }
        
        try:
            html_message = render_to_string('emails/event_reminder.html', context)
        except:
            html_message = f"<p>Rappel: {event.title} aura lieu le {event.date}</p>"
        
        email = EmailMessage(
            subject=f"Rappel - {event.title} commence bientôt!",
            body=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL or "noreply@eventplatform.com",
            to=[reservation.user.email],
        )
        email.content_subtype = "html"
        email.send(fail_silently=True)


def send_payment_confirmation(reservation):
    """
    Envoyer une confirmation de paiement
    """
    context = {
        'user': reservation.user,
        'event': reservation.ticket.event,
        'amount': reservation.total_amount,
        'reservation_id': reservation.id,
    }
    
    try:
        html_message = render_to_string('emails/payment_confirmation.html', context)
    except:
        html_message = f"<p>Votre paiement de {reservation.total_amount}€ a été reçu.</p>"
    
    email = EmailMessage(
        subject=f"Paiement confirmé - {reservation.ticket.event.title}",
        body=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL or "noreply@eventplatform.com",
        to=[reservation.user.email],
    )
    email.content_subtype = "html"
    
    email.send(fail_silently=True)