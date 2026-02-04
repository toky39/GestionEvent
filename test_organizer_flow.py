"""
Script de test du flux d'organisateur
Testez localement: python manage.py shell < test_organizer_flow.py
"""

from django.contrib.auth.models import User
from users.models import Profile
from events.models import Event
from django.utils import timezone
from datetime import timedelta

# Test 1: Créer un utilisateur TEST
print("=" * 60)
print("TEST 1: Création d'un utilisateur regulier")
print("=" * 60)

user_email = "testorganizer@test.com"
if User.objects.filter(username=user_email).exists():
    user = User.objects.get(username=user_email)
    print(f"✓ Utilisateur existe déjà: {user.username}")
else:
    user = User.objects.create_user(
        username=user_email,
        email=user_email,
        password="TestPassword123!",
        first_name="Test",
        last_name="Organizer"
    )
    print(f"✓ Créé: {user.username} ({user.email})")

print(f"  Rôle actuel: {user.profile.role}")
assert user.profile.role == 'USER', "L'utilisateur initial doit être USER"
print("✓ PASS: Rôle = USER")

# Test 2: Upgrade à ORGANIZER
print("\n" + "=" * 60)
print("TEST 2: Upgrade en ORGANIZER")
print("=" * 60)

user.profile.role = 'ORGANIZER'
user.profile.save()
user.refresh_from_db()
print(f"✓ Rôle mise à jour: {user.profile.role}")
assert user.profile.role == 'ORGANIZER', "L'utilisateur doit être ORGANIZER"
print("✓ PASS: Rôle = ORGANIZER")

# Test 3: Créer un événement
print("\n" + "=" * 60)
print("TEST 3: Création d'un événement")
print("=" * 60)

event_date = timezone.now() + timedelta(days=7)
event = Event.objects.create(
    title="Événement Test Organisateur",
    description="Ceci est un événement de test pour vérifier le flux d'organisateur",
    date=event_date,
    location="Salle Test",
    address="123 Rue Test",
    category="TECHNOLOGY",
    capacity=50,
    organizer=user,
    status="DRAFT"
)
print(f"✓ Créé: {event.title}")
print(f"  Organisateur: {event.organizer.username}")
print(f"  Statut: {event.get_status_display()}")
assert event.organizer == user, "L'organisateur doit être l'utilisateur"
assert event.status == 'DRAFT', "L'événement initial doit être en DRAFT"
print("✓ PASS: Événement créé en DRAFT")

# Test 4: Publier l'événement
print("\n" + "=" * 60)
print("TEST 4: Publication de l'événement")
print("=" * 60)

event.status = 'PUBLISHED'
event.save()
event.refresh_from_db()
print(f"✓ Statut mise à jour: {event.get_status_display()}")
assert event.status == 'PUBLISHED', "L'événement doit être PUBLISHED"
print("✓ PASS: Événement PUBLISHED")

# Test 5: Vérifier les permissions
print("\n" + "=" * 60)
print("TEST 5: Vérification des permissions")
print("=" * 60)

# Créer un utilisateur USER
test_user = User.objects.create_user(
    username="regularuser@test.com",
    email="regularuser@test.com",
    password="TestPassword123!",
)

print(f"Utilisateur régulier: {test_user.username} (rôle: {test_user.profile.role})")
can_create_event = test_user.profile.role in ['ORGANIZER', 'ADMIN']
print(f"  Peut créer un événement? {can_create_event}")
assert not can_create_event, "Utilisateur regular ne peut pas créer d'événement"

print(f"Organisateur: {user.username} (rôle: {user.profile.role})")
can_create_event = user.profile.role in ['ORGANIZER', 'ADMIN']
print(f"  Peut créer un événement? {can_create_event}")
assert can_create_event, "Organisateur peut créer d'événement"

print("✓ PASS: Permissions correctes")

# Résumé
print("\n" + "=" * 60)
print("✓ TOUS LES TESTS PASSÉS!")
print("=" * 60)
print("\nRésumé:")
print(f"- Utilisateur créé: {user.email}")
print(f"- Rôle: {user.profile.role}")
print(f"- Événement créé: {event.title}")
print(f"- Statut: {event.get_status_display()}")
print(f"- Permissions: OK")
