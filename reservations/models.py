# reservations/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from events.models import Event, Ticket
import uuid

# ================================
# MODÈLE RESERVATION
# ================================
class Reservation(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('CONFIRMED', 'Confirmé'),
        ('PAID', 'Payé'),
        ('CANCELLED', 'Annulé'),
        ('COMPLETED', 'Complété'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reservations')
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='reservations')
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    qr_code = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    # Check-in fields
    is_checked_in = models.BooleanField(default=False)
    checked_in_at = models.DateTimeField(blank=True, null=True)
    checked_in_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name='checked_in_reservations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.ticket} ({self.quantity})"

    @property
    def total_amount(self):
        return self.quantity * self.ticket.price

    def cancel(self):
        self.status = 'CANCELLED'
        self.cancelled_at = timezone.now()
        self.save()

    def check_in(self, checked_in_by=None):
        """Enregistrer le check-in pour cette réservation"""
        if self.is_checked_in:
            return False, "Cette réservation a déjà été utilisée"
        
        if self.status != 'PAID':
            return False, "Seules les réservations payées peuvent être utilisées"
        
        self.is_checked_in = True
        self.checked_in_at = timezone.now()
        self.checked_in_by = checked_in_by
        self.status = 'COMPLETED'
        self.save()
        
        # Créer un enregistrement CheckIn pour l'historique
        CheckIn.objects.create(
            reservation=self,
            checked_in_by=checked_in_by,
        )
        
        return True, "Check-in réussi"


# ================================
# MODÈLE PAYMENT
# ================================
class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('SIMULATED', 'Simulé'),
        ('CARD', 'Carte Bancaire'),
        ('PAYPAL', 'PayPal'),
        ('STRIPE', 'Stripe'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('PROCESSING', 'En traitement'),
        ('COMPLETED', 'Complété'),
        ('FAILED', 'Échoué'),
        ('REFUNDED', 'Remboursé'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reservation = models.OneToOneField(Reservation, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='SIMULATED')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    transaction_id = models.CharField(max_length=255, unique=True, blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.reservation.user.username} - {self.amount} ({self.method})"

    def complete(self):
        self.status = 'COMPLETED'
        self.completed_at = timezone.now()
        self.save()
        # Mettre à jour la réservation
        self.reservation.status = 'PAID'
        self.reservation.save()


# ================================
# MODÈLE NOTIFICATION
# ================================
class Notification(models.Model):
    TYPE_CHOICES = [
        ('EVENT_CREATED', 'Événement créé'),
        ('RESERVATION_CONFIRMED', 'Réservation confirmée'),
        ('PAYMENT_RECEIVED', 'Paiement reçu'),
        ('TICKET_REMINDER', 'Rappel de billet'),
        ('EVENT_CANCELLED', 'Événement annulé'),
        ('REFUND_PROCESSED', 'Remboursement traité'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_event = models.ForeignKey(Event, on_delete=models.CASCADE, null=True, blank=True)
    related_reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, null=True, blank=True)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.title}"


# ================================
# MODÈLE REVIEW
# ================================
class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('user', 'event')

    def __str__(self):
        return f"{self.user.username} - {self.event.title} ({self.rating}⭐)"


# ================================
# MODÈLE CHECK-IN
# ================================
class CheckIn(models.Model):
    """Enregistre chaque vérification/utilisation d'un billet"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name='check_ins')
    checked_in_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name='performed_check_ins')
    checked_in_at = models.DateTimeField(auto_now_add=True)
    entry_point = models.CharField(max_length=100, blank=True, help_text="Point d'entrée (ex: Entrée A, Entrée B)")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-checked_in_at']

    def __str__(self):
        return f"{self.reservation.user.username} - {self.checked_in_at.strftime('%Y-%m-%d %H:%M:%S')}"