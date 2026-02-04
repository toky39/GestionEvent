from reservations.models import Payment

def simulate_payment(reservation):
    Payment.objects.create(
        reservation=reservation,
        amount=reservation.quantity * reservation.ticket.price,
        method='SIMULATED'
    )
    reservation.status = 'PAID'
    reservation.save()