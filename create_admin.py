import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'event_plateform.settings')
django.setup()

from django.contrib.auth.models import User

# Create superuser
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@test.com', 'admin123')
    print("✓ Superuser 'admin' créé avec succès!")
    print("  Email: admin@test.com")
    print("  Mot de passe: admin123")
else:
    print("Superuser 'admin' existe déjà")
