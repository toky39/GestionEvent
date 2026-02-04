from django.db import transaction
from reservations.models import Reservation

@transaction.atomic
def create_reservation(user, ticket, quantity):
    """
    Créer une réservation pour un billet.
    La disponibilité est calculée à partir du nombre vendu, pas de la modification de quantity.
    """
    # Vérifier la disponibilité
    available = ticket.available_count
    if available < quantity:
        raise ValueError("Plus assez de places disponibles")
    
    # Créer la réservation
    reservation = Reservation.objects.create(
        user=user,
        ticket=ticket,
        quantity=quantity,
        status='CONFIRMED'
    )
    return reservation