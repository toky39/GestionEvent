from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.db.models import Q
from django.http import JsonResponse
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from .models import Event, Session, Ticket
from reservations.models import Reservation, Review
from .serializers import EventSerializer, SessionSerializer, TicketSerializer
from .permissions import IsOrganizer
from .forms import EventForm, SessionForm, TicketForm

# ================================
# VUES BASÉES SUR LES CLASSES (WEB)
# ================================

class EventListView(ListView):
    model = Event
    template_name = 'events/event_list.html'
    context_object_name = 'events'
    paginate_by = 12

    def get_queryset(self):
        queryset = Event.objects.filter(status='PUBLISHED')
        
        # Recherche
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search)
            )
        
        # Filtre par catégorie
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category=category)
        
        # Filtre par localisation
        location = self.request.GET.get('location')
        if location:
            queryset = queryset.filter(location__icontains=location)
        
        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Event.CATEGORY_CHOICES
        context['search'] = self.request.GET.get('search', '')
        return context


class EventDetailView(DetailView):
    model = Event
    template_name = 'events/event_detail.html'
    context_object_name = 'event'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['sessions'] = self.object.sessions.all()
        context['tickets'] = self.object.event_tickets.all()
        context['reviews'] = self.object.reviews.all().order_by('-created_at')
        context['average_rating'] = sum([r.rating for r in context['reviews']]) / len(context['reviews']) if context['reviews'] else 0
        return context


class EventCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = 'events/event_form.html'
    success_url = reverse_lazy('users:dashboard')
    login_url = 'users:login'

    def test_func(self):
        """Vérifier que l'utilisateur est organisateur"""
        return self.request.user.profile.role == 'ORGANIZER'
    
    def handle_no_permission(self):
        """Rediriger vers upgrade si pas organisateur"""
        messages.error(self.request, "Vous devez être organisateur pour créer un événement.")
        return redirect('users:upgrade_to_organizer')

    def form_valid(self, form):
        form.instance.organizer = self.request.user
        form.instance.status = 'DRAFT'
        messages.success(self.request, "Événement créé en brouillon. Publiez-le pour que les utilisateurs le voient.")
        return super().form_valid(form)


class EventUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Event
    form_class = EventForm
    template_name = 'events/event_form.html'
    login_url = 'users:login'

    def test_func(self):
        return self.get_object().organizer == self.request.user
    
    def get_success_url(self):
        return reverse_lazy('events:manage_event', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_update'] = True
        return context


class EventDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Event
    template_name = 'events/event_confirm_delete.html'
    login_url = 'users:login'

    def test_func(self):
        return self.get_object().organizer == self.request.user
    
    def get_success_url(self):
        messages.success(self.request, "Événement supprimé.")
        return reverse_lazy('users:dashboard')


@login_required(login_url='users:login')
def manage_event(request, pk):
    """Vue de gestion complète d'un événement"""
    event = get_object_or_404(Event, pk=pk, organizer=request.user)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'publish':
            event.status = 'PUBLISHED'
            event.save()
        elif action == 'cancel':
            event.status = 'CANCELLED'
            event.save()
    
    sessions = event.sessions.all()
    tickets = event.event_tickets.all()
    reservations = Reservation.objects.filter(ticket__event=event)
    
    context = {
        'event': event,
        'sessions': sessions,
        'tickets': tickets,
        'reservations': reservations,
        'total_sales': event.total_sales,
    }
    return render(request, 'events/manage_event.html', context)


# ================================
# VUES DE GESTION DES SESSIONS & TICKETS
# ================================

@login_required(login_url='users:login')
def add_session(request, event_pk):
    event = get_object_or_404(Event, pk=event_pk, organizer=request.user)
    
    if request.method == 'POST':
        form = SessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.event = event
            session.save()
            return redirect('events:manage_event', pk=event.pk)
    else:
        form = SessionForm()
    
    return render(request, 'events/session_form.html', {'form': form, 'event': event})


@login_required(login_url='users:login')
def add_ticket(request, event_pk):
    event = get_object_or_404(Event, pk=event_pk, organizer=request.user)
    
    if request.method == 'POST':
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.event = event
            ticket.save()
            messages.success(request, "Billet ajouté avec succès.")
            return redirect('events:manage_event', pk=event.pk)
    else:
        form = TicketForm()
    
    return render(request, 'events/ticket_form.html', {'form': form, 'event': event})


@login_required(login_url='users:login')
def edit_ticket(request, event_pk, ticket_id):
    """Modifier un ticket"""
    event = get_object_or_404(Event, pk=event_pk, organizer=request.user)
    ticket = get_object_or_404(Ticket, id=ticket_id, event=event)
    
    if request.method == 'POST':
        form = TicketForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            messages.success(request, "Billet modifié avec succès.")
            return redirect('events:manage_event', pk=event.pk)
    else:
        form = TicketForm(instance=ticket)
    
    # Disable category field during edit to maintain unique_together constraint
    form.fields['category'].disabled = True
    
    context = {'form': form, 'event': event, 'ticket': ticket, 'is_edit': True}
    return render(request, 'events/ticket_form.html', context)


@login_required(login_url='users:login')
def delete_ticket(request, event_pk, ticket_id):
    """Supprimer un ticket"""
    event = get_object_or_404(Event, pk=event_pk, organizer=request.user)
    ticket = get_object_or_404(Ticket, id=ticket_id, event=event)
    
    if request.method == 'POST':
        ticket.delete()
        messages.success(request, "Billet supprimé avec succès.")
        return redirect('events:manage_event', pk=event.pk)
    
    context = {'ticket': ticket, 'event': event}
    return render(request, 'events/ticket_confirm_delete.html', context)


@login_required(login_url='users:login')
def confirm_cancel_event(request, pk):
    """Afficher la confirmation avant d'annuler un événement"""
    event = get_object_or_404(Event, pk=pk, organizer=request.user)
    
    if request.method == 'POST':
        # Effectuer l'annulation
        event.status = 'CANCELLED'
        event.save()
        messages.success(request, "Événement annulé avec succès.")
        return redirect('users:dashboard')
    
    # Compter les réservations
    from reservations.models import Reservation
    reservation_count = Reservation.objects.filter(ticket__event=event).count()
    
    context = {'event': event, 'reservation_count': reservation_count}
    return render(request, 'events/event_confirm_cancel.html', context)


# ================================
# VIEWSETS POUR L'API REST
# ================================

class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsOrganizer()]
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)


class SessionViewSet(viewsets.ModelViewSet):
    queryset = Session.objects.all()
    serializer_class = SessionSerializer


class TicketViewSet(viewsets.ModelViewSet):
    queryset = Ticket.objects.all()
    serializer_class = TicketSerializer
