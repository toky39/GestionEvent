from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Reservation, Payment, Notification, Review, CheckIn
from events.models import Event, Ticket
from .services.reservation_service import create_reservation
from .services.payment_service import simulate_payment
from .services.pdf_service import generate_ticket_pdf
from .services.email_service import send_reservation_confirmation, send_payment_confirmation
from .services.qr_service import generate_reservation_qr
from .forms import ReservationForm, ReviewForm


# ================================
# VUES WEB
# ================================

@login_required(login_url='users:login')
def reserve_ticket_view(request, ticket_id):
    """Réserver un ticket via formulaire web"""
    ticket = get_object_or_404(Ticket, id=ticket_id)
    
    if request.method == 'POST':
        form = ReservationForm(request.POST)
        if form.is_valid():
            quantity = form.cleaned_data['quantity']
            
            if quantity > ticket.available_count:
                messages.error(request, "Pas assez de places disponibles.")
                return redirect('events:event_detail', pk=ticket.event.pk)
            
            reservation = create_reservation(
                user=request.user,
                ticket=ticket,
                quantity=quantity
            )
            
            # Générer et stocker le code QR unique pour cette réservation
            try:
                qr_code_base64 = generate_reservation_qr(reservation)
                reservation.qr_code = qr_code_base64
                reservation.save()
            except Exception as e:
                print(f"Erreur lors de la génération du QR code: {e}")
            
            # Envoyer un email de confirmation de réservation
            try:
                send_reservation_confirmation(reservation)
            except Exception as e:
                print(f"Erreur lors de l'envoi de l'email: {e}")
            
            # Rediriger vers le paiement
            return redirect('reservations:payment', reservation_id=reservation.id)
    else:
        form = ReservationForm()
    
    context = {'form': form, 'ticket': ticket}
    return render(request, 'reservations/reserve_ticket.html', context)


@login_required(login_url='users:login')
def payment_view(request, reservation_id):
    """Page de paiement"""
    reservation = get_object_or_404(Reservation, id=reservation_id, user=request.user)
    
    if request.method == 'POST':
        # Vérifier si un paiement existe déjà (pour éviter les doublons en cas de double-clic)
        payment = Payment.objects.filter(reservation=reservation).first()
        
        if not payment:
            # Créer le paiement s'il n'existe pas
            payment = Payment.objects.create(
                reservation=reservation,
                amount=reservation.total_amount,
                method='SIMULATED',
                status='COMPLETED',
                transaction_id=f'SIM_{reservation.id}'
            )
            payment.complete()
        
        # Mettre à jour le statut de la réservation
        reservation.status = 'PAID'
        reservation.save()
        
        # Créer une notification
        Notification.objects.create(
            user=request.user,
            type='PAYMENT_RECEIVED',
            title='Paiement Reçu',
            message=f'Votre réservation pour {reservation.ticket.event.title} a été confirmée.',
            related_event=reservation.ticket.event,
            related_reservation=reservation
        )
        
        # Envoyer un email de confirmation de paiement
        try:
            send_payment_confirmation(reservation)
        except Exception as e:
            print(f"Erreur lors de l'envoi de l'email de paiement: {e}")
        
        messages.success(request, "Paiement confirmé!")
        return redirect('reservations:reservation_detail', reservation_id=reservation.id)
    
    context = {
        'reservation': reservation,
        'total': reservation.total_amount,
    }
    return render(request, 'reservations/payment.html', context)


@login_required(login_url='users:login')
def reservation_detail_view(request, reservation_id):
    """Détails d'une réservation"""
    reservation = get_object_or_404(Reservation, id=reservation_id, user=request.user)
    context = {'reservation': reservation}
    return render(request, 'reservations/reservation_detail.html', context)


@login_required(login_url='users:login')
def my_reservations(request):
    """Mes réservations"""
    reservations = Reservation.objects.filter(user=request.user).order_by('-created_at')
    context = {'reservations': reservations}
    return render(request, 'reservations/my_reservations.html', context)


@login_required(login_url='users:login')
def download_ticket(request, reservation_id):
    """Télécharger le billet PDF"""
    reservation = get_object_or_404(Reservation, id=reservation_id, user=request.user)
    
    if reservation.status != 'PAID':
        messages.error(request, "Votre réservation n'est pas payée.")
        return redirect('reservations:reservation_detail', reservation_id=reservation.id)
    
    return generate_ticket_pdf(reservation)


@login_required(login_url='users:login')
def add_review(request, event_id):
    """Ajouter un avis"""
    event = get_object_or_404(Event, id=event_id)
    
    # Vérifier que l'utilisateur a assisté à l'événement
    reservation = Reservation.objects.filter(
        user=request.user,
        ticket__event=event,
        status='PAID'
    ).exists()
    
    if not reservation:
        messages.error(request, "Vous pouvez seulement évaluer les événements auxquels vous avez participé.")
        return redirect('events:event_detail', pk=event.id)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.event = event
            review.save()
            messages.success(request, "Votre avis a été ajouté.")
            return redirect('events:event_detail', pk=event.id)
    else:
        form = ReviewForm()
    
    context = {'form': form, 'event': event}
    return render(request, 'reservations/add_review.html', context)


@login_required(login_url='users:login')
@login_required(login_url='users:login')
def cancel_reservation(request, reservation_id):
    """Afficher la confirmation avant d'annuler une réservation"""
    reservation = get_object_or_404(Reservation, id=reservation_id, user=request.user)
    
    if request.method == 'POST':
        # Effectuer l'annulation
        if reservation.status in ['PENDING', 'CONFIRMED', 'PAID']:
            reservation.cancel()
            
            # Traiter le remboursement
            if reservation.payment and reservation.payment.status == 'COMPLETED':
                reservation.payment.status = 'REFUNDED'
                reservation.payment.save()
            
            # Créer une notification
            Notification.objects.create(
                user=request.user,
                type='REFUND_PROCESSED',
                title='Réservation Annulée',
                message='Votre réservation a été annulée et un remboursement a été traité.',
                related_reservation=reservation
            )
            
            messages.success(request, "Réservation annulée avec succès. Un remboursement vous sera traité.")
        return redirect('reservations:my_reservations')
    
    # GET: Afficher la page de confirmation
    context = {'reservation': reservation}
    return render(request, 'reservations/reservation_confirm_cancel.html', context)


@login_required(login_url='users:login')
def check_in_reservation(request, reservation_id):
    """
    Vue pour faire le check-in d'une réservation (scan QR ou entrée manuelle).
    Accès limité aux organisateurs et administrateurs.
    """
    reservation = get_object_or_404(Reservation, id=reservation_id)
    user_profile = request.user.profile
    
    # Vérifier l'accès: l'utilisateur doit être organisateur/admin de l'événement
    event = reservation.ticket.event
    is_organizer = event.organizer == request.user
    is_admin = user_profile.role == 'ADMIN'
    
    if not (is_organizer or is_admin):
        messages.error(request, "Vous n'avez pas accès à cette opération.")
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        success, message = reservation.check_in(checked_in_by=request.user)
        
        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)
        
        return redirect('events:manage_event', pk=event.id)
    
    context = {
        'reservation': reservation,
        'event': event,
    }
    return render(request, 'reservations/check_in.html', context)


# ================================
# API REST
# ================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reserve_ticket(request):
    """API: Réserver un ticket"""
    ticket_id = request.data.get('ticket_id')
    quantity = int(request.data.get('quantity', 1))

    ticket = Ticket.objects.get(id=ticket_id)

    reservation = create_reservation(
        user=request.user,
        ticket=ticket,
        quantity=quantity
    )

    simulate_payment(reservation)

    return Response({
        "message": "Réservation confirmée",
        "reservation_id": str(reservation.id)
    })


@api_view(['GET'])
def sales_stats(request):
    """API: Statistiques de ventes"""
    total_sales = Payment.objects.filter(status='COMPLETED').count()
    total_amount = sum([p.amount for p in Payment.objects.filter(status='COMPLETED')])
    
    return Response({
        "total_sales": total_sales,
        "total_amount": float(total_amount),
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_check_in(request):
    """
    API: Faire un check-in pour une réservation.
    POST /api/check-in/
    {
        "reservation_id": "uuid",
        "entry_point": "Entrée A"  # optionnel
    }
    """
    reservation_id = request.data.get('reservation_id')
    entry_point = request.data.get('entry_point', '')
    
    if not reservation_id:
        return Response(
            {"error": "reservation_id est requis"},
            status=400
        )
    
    try:
        reservation = Reservation.objects.get(id=reservation_id)
    except Reservation.DoesNotExist:
        return Response(
            {"error": "Réservation non trouvée"},
            status=404
        )
    
    # Vérifier l'accès
    event = reservation.ticket.event
    user_profile = request.user.profile
    is_organizer = event.organizer == request.user
    is_admin = user_profile.role == 'ADMIN'
    
    if not (is_organizer or is_admin):
        return Response(
            {"error": "Accès refusé"},
            status=403
        )
    
    # Faire le check-in
    success, message = reservation.check_in(checked_in_by=request.user)
    
    if success:
        # Enregistrer le point d'entrée si fourni
        check_in = CheckIn.objects.filter(reservation=reservation).latest('checked_in_at')
        if entry_point:
            check_in.entry_point = entry_point
            check_in.save()
        
        return Response({
            "success": True,
            "message": message,
            "reservation_id": str(reservation.id),
            "user": reservation.user.get_full_name() or reservation.user.username,
            "ticket": reservation.ticket.name,
            "quantity": reservation.quantity,
        })
    else:
        return Response(
            {"error": message},
            status=400
        )