# Gestion des Places en Temps Réel
from django.db import transaction
from reservations.models import Reservation, Payment
from django.core.exceptions import ValidationError

@transaction.atomic
def create_reservation(user, ticket, quantity):
    if ticket.quantity < quantity:
        raise ValidationError("Plus assez de places disponibles")

    ticket.quantity -= quantity
    ticket.save()

    reservation = Reservation.objects.create(
        user=user,
        ticket=ticket,
        quantity=quantity,
        status='CONFIRMED'
    )

    return reservation

# reservations/services.py
def simulate_payment(reservation):
    Payment.objects.create(
        reservation=reservation,
        amount=reservation.quantity * reservation.ticket.price,
        method='SIMULATED'
    )
    reservation.status = 'PAID'
    reservation.save()