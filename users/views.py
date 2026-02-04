# users/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.generic import ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework import status
from .models import Profile
from .forms import UserRegistrationForm, UserLoginForm, ProfileForm
from events.models import Event
from reservations.models import Reservation


# ================================
# AUTHENTIFICATION - WEB
# ================================

def register(request):
    """Inscription"""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Compte créé avec succès! Vous pouvez maintenant vous connecter.")
            return redirect('users:login')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'users/register.html', {'form': form})


def login_view(request):
    """Connexion"""
    if request.user.is_authenticated:
        return redirect('users:dashboard')
    
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            
            try:
                user = User.objects.get(email=email)
                user = authenticate(request, username=user.username, password=password)
                if user is not None:
                    login(request, user)
                    messages.success(request, f"Bienvenue {user.first_name or user.username}!")
                    return redirect('users:dashboard')
                else:
                    messages.error(request, "Email ou mot de passe incorrect.")
            except User.DoesNotExist:
                messages.error(request, "Email ou mot de passe incorrect.")
    else:
        form = UserLoginForm()
    
    return render(request, 'users/login.html', {'form': form})


@login_required(login_url='users:login')
def logout_view(request):
    """Déconnexion"""
    logout(request)
    messages.success(request, "Vous êtes déconnecté.")
    return redirect('home')


# ================================
# PROFIL & DASHBOARD - WEB
# ================================

@login_required(login_url='users:login')
def profile_view(request):
    """Voir et éditer le profil"""
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user.profile)
        if form.is_valid():
            form.save()
            # Mettre à jour le User
            request.user.first_name = form.cleaned_data.get('first_name', '')
            request.user.last_name = form.cleaned_data.get('last_name', '')
            request.user.save()
            messages.success(request, "Profil mis à jour.")
            return redirect('users:profile')
    else:
        form = ProfileForm(instance=request.user.profile, initial={
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
        })
    
    return render(request, 'users/profile.html', {'form': form})


@login_required(login_url='users:login')
def dashboard(request):
    """Dashboard utilisateur"""
    user_profile = request.user.profile
    
    if user_profile.role == 'ORGANIZER':
        # Dashboard Organisateur
        events = Event.objects.filter(organizer=request.user)
        reservations = Reservation.objects.filter(ticket__event__organizer=request.user)
        
        context = {
            'events': events,
            'reservations': reservations,
            'total_events': events.count(),
            'total_reservations': reservations.count(),
            'total_sales': sum([r.total_amount for r in reservations if r.status == 'PAID']),
        }
        return render(request, 'users/dashboard_organizer.html', context)
    
    elif user_profile.role == 'ADMIN':
        # Dashboard Admin
        all_users = User.objects.all()
        all_events = Event.objects.all()
        all_reservations = Reservation.objects.all()
        
        context = {
            'total_users': all_users.count(),
            'total_events': all_events.count(),
            'total_reservations': all_reservations.count(),
            'recent_events': all_events.order_by('-created_at')[:5],
        }
        return render(request, 'users/dashboard_admin.html', context)
    
    else:
        # Dashboard Utilisateur classique
        reservations = Reservation.objects.filter(user=request.user)
        upcoming_events = Event.objects.filter(
            event_tickets__reservations__user=request.user,
            status='PUBLISHED'
        ).distinct()
        
        context = {
            'reservations': reservations,
            'upcoming_events': upcoming_events,
            'total_reservations': reservations.count(),
        }
        return render(request, 'users/dashboard.html', context)


@login_required(login_url='users:login')
def upgrade_to_organizer(request):
    """Demander d'être organisateur"""
    if request.method == 'POST':
        profile = request.user.profile
        if profile.role == 'USER':
            profile.role = 'ORGANIZER'
            profile.save()
            messages.success(request, "Vous êtes maintenant organisateur!")
            return redirect('users:dashboard')
    
    return render(request, 'users/upgrade_to_organizer.html')


# ================================
# ADMIN - WEB
# ================================

@login_required(login_url='users:login')
def users_management(request):
    """Gestion des utilisateurs (admin seulement)"""
    if request.user.profile.role != 'ADMIN':
        messages.error(request, "Accès refusé.")
        return redirect('users:dashboard')
    
    users = User.objects.all().order_by('-date_joined')
    context = {'users': users}
    return render(request, 'users/users_management.html', context)


@login_required(login_url='users:login')
def change_user_role(request, user_id):
    """Changer le rôle d'un utilisateur"""
    if request.user.profile.role != 'ADMIN':
        messages.error(request, "Accès refusé.")
        return redirect('users:dashboard')
    
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        new_role = request.POST.get('role')
        user.profile.role = new_role
        user.profile.save()
        messages.success(request, f"Rôle de {user.username} changé à {new_role}.")
        return redirect('users:users_management')
    
    return render(request, 'users/change_user_role.html', {'user': user})


# ================================
# API REST - AUTHENTIFICATION
# ================================

@api_view(['POST'])
def register_api(request):
    username = request.data.get('username')
    email = request.data.get('email')
    password = request.data.get('password')
    role = request.data.get('role', 'USER')

    if not username or not password:
        return Response(
            {"error": "Username et password requis"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(username=username).exists():
        return Response(
            {"error": "Utilisateur déjà existant"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password
    )

    user.profile.role = role
    user.profile.save()

    token, _ = Token.objects.get_or_create(user=user)

    return Response({
        "message": "Utilisateur créé avec succès",
        "token": token.key,
        "role": user.profile.role
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def login_api(request):
    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(username=username, password=password)

    if not user:
        return Response(
            {"error": "Identifiants invalides"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    token, _ = Token.objects.get_or_create(user=user)

    return Response({
        "token": token.key,
        "username": user.username,
        "role": user.profile.role
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile_api(request):
    user = request.user

    return Response({
        "username": user.username,
        "email": user.email,
        "role": user.profile.role,
        "can_create_event": user.profile.role in ['ORGANIZER', 'ADMIN']
    })

# ================================
# STATISTIQUES
# ================================

@login_required(login_url='users:login')
def organizer_statistics(request):
    """Tableau de bord avec statistiques de ventes pour les organisateurs"""
    # Vérifier que l'utilisateur est organisateur
    if request.user.profile.role not in ['ORGANIZER', 'ADMIN']:
        messages.error(request, "Accès refusé. Vous devez être organisateur.")
        return redirect('users:dashboard')
    
    from reservations.services.stats_services import get_organizer_statistics
    
    stats = get_organizer_statistics(request.user)
    
    # Calculer le taux de conversion
    conversion_rate = 0
    if stats['total_events'] > 0:
        conversion_rate = round((stats['published_events'] / stats['total_events']) * 100)
    
    context = {
        'stats': stats,
        'total_revenue': f"{stats['total_revenue']:.2f}",
        'conversion_rate': conversion_rate,
    }
    
    return render(request, 'users/organizer_statistics.html', context)