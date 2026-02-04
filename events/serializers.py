# events/serializers.py
from rest_framework import serializers
from .models import Event, Session, Ticket # Importez les 3 modèles

class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = '__all__'

class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = '__all__'

class EventSerializer(serializers.ModelSerializer):
    # Optionnel : pour afficher les sessions et tickets directement dans l'événement
    sessions = SessionSerializer(many=True, read_only=True)
    event_tickets = TicketSerializer(many=True, read_only=True)

    class Meta:
        model = Event
        fields = '__all__'