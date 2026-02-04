from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.utils import timezone

# ================================
# MODÈLE EVENT
# ================================
class Event(models.Model):
    CATEGORY_CHOICES = [
        ('TECHNOLOGY', 'Technologie'),
        ('BUSINESS', 'Business'),
        ('ENTERTAINMENT', 'Divertissement'),
        ('SPORTS', 'Sports'),
        ('EDUCATION', 'Éducation'),
        ('HEALTH', 'Santé'),
        ('CULTURAL', 'Culturel'),
        ('OTHER', 'Autre'),
    ]

    STATUS_CHOICES = [
        ('DRAFT', 'Brouillon'),
        ('PUBLISHED', 'Publié'),
        ('ONGOING', 'En cours'),
        ('COMPLETED', 'Terminer'),
        ('CANCELLED', 'Annulé'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    date = models.DateTimeField()
    location = models.CharField(max_length=255)
    address = models.CharField(max_length=512, null=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='OTHER')
    organizer = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='organized_events')
    image = models.ImageField(upload_to='events/', null=True, blank=True)
    capacity = models.IntegerField(default=100, validators=[MinValueValidator(1)])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['-date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return self.title

    @property
    def is_upcoming(self):
        return self.date > timezone.now()

    @property
    def total_sales(self):
        from reservations.models import Reservation, Payment
        return Payment.objects.filter(
            reservation__ticket__event=self,
            reservation__status='PAID'
        ).aggregate(total=models.Sum('amount'))['total'] or 0
    

# ================================
# MODÈLE SESSION
# ================================
class Session(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='sessions'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    room = models.CharField(max_length=100, blank=True)
    speaker = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['start_time']

    def __str__(self):
        return f"{self.event.title} - {self.title}"


# ================================
# MODÈLE TICKET
# ================================
class Ticket(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='event_tickets'
    )
    category = models.CharField(max_length=50)  # Standard, VIP, Premium, etc.
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('event', 'category')
        ordering = ['price']

    def __str__(self):
        return f"{self.event.title} - {self.category}"

    @property
    def sold_count(self):
        from reservations.models import Reservation
        return Reservation.objects.filter(
            ticket=self,
            status__in=['CONFIRMED', 'PAID']
        ).aggregate(total=models.Sum('quantity'))['total'] or 0

    @property
    def available_count(self):
        return max(0, self.quantity - self.sold_count)