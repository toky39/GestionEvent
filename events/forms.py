# events/forms.py
from django import forms
from django.core.exceptions import ValidationError
from .models import Event, Session, Ticket

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'description', 'date', 'location', 'address', 'category', 'capacity', 'image']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de l\'événement'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Description détaillée'
            }),
            'date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ville ou lieu'
            }),
            'address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Adresse complète'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'capacity': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Capacité maximale'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control'
            }),
        }

    def clean_date(self):
        from django.utils import timezone
        date = self.cleaned_data.get('date')
        if date and date < timezone.now():
            raise ValidationError("La date de l'événement doit être dans le futur.")
        return date


class SessionForm(forms.ModelForm):
    class Meta:
        model = Session
        fields = ['title', 'description', 'start_time', 'end_time', 'room', 'speaker']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de la session'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'start_time': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_time': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'room': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Salle/Lieu'
            }),
            'speaker': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Intervenant'
            }),
        }


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['category', 'description', 'price', 'quantity']
        widgets = {
            'category': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Type de billet (Standard, VIP, etc.)'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description du billet'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01',
                'type': 'number'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de billets disponibles'
            }),
        }


class SessionFormSet(forms.BaseInlineFormSet):
    def clean(self):
        super().clean()
        for form in self.forms:
            if form.cleaned_data:
                start = form.cleaned_data.get('start_time')
                end = form.cleaned_data.get('end_time')
                if start and end and start >= end:
                    raise ValidationError("L'heure de début doit être antérieure à l'heure de fin.")
