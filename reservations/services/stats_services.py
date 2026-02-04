from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
import plotly.graph_objects as go
import plotly.express as px
from reservations.models import Payment, Reservation
from events.models import Event

def total_sales():
    """Total des ventes globales"""
    return Payment.objects.aggregate(
        total=Sum('amount')
    )['total'] or 0


def sales_by_event(organizer=None):
    """Revenu par événement"""
    query = Payment.objects.filter(
        status='COMPLETED'
    ).select_related('reservation__ticket__event')
    
    if organizer:
        query = query.filter(reservation__ticket__event__organizer=organizer)
    
    data = {}
    for payment in query:
        event = payment.reservation.ticket.event
        event_name = event.title
        if event_name not in data:
            data[event_name] = 0
        data[event_name] += payment.amount
    
    return data


def sales_by_ticket_category(event=None):
    """Revenu par catégorie de billet"""
    query = Reservation.objects.filter(
        payment__status='COMPLETED'
    ).select_related('ticket')
    
    if event:
        query = query.filter(ticket__event=event)
    
    data = {}
    for reservation in query:
        category = reservation.ticket.category
        if category not in data:
            data[category] = 0
        data[category] += reservation.total_amount
    
    return data


def sales_timeline(organizer=None, days=30):
    """Ventes par jour sur les N derniers jours"""
    start_date = timezone.now() - timedelta(days=days)
    
    query = Payment.objects.filter(
        status='COMPLETED',
        created_at__gte=start_date
    )
    
    if organizer:
        query = query.filter(reservation__ticket__event__organizer=organizer)
    
    data = {}
    for payment in query:
        date_key = payment.created_at.date()
        if date_key not in data:
            data[date_key] = 0
        data[date_key] += payment.amount
    
    # Trier par date
    sorted_data = dict(sorted(data.items()))
    return sorted_data


def generate_sales_by_event_chart(organizer=None):
    """Générer un graphique Plotly: Revenu par événement"""
    sales = sales_by_event(organizer)
    
    if not sales:
        return None
    
    fig = go.Figure(data=[
        go.Bar(
            x=list(sales.keys()),
            y=list(sales.values()),
            marker=dict(color='#007bff'),
            text=[f"{v:.2f} €" for v in sales.values()],
            textposition='auto',
        )
    ])
    
    fig.update_layout(
        title="Revenu par Événement",
        xaxis_title="Événement",
        yaxis_title="Montant (€)",
        hovermode='x unified',
        template="plotly_white",
        height=400
    )
    
    return fig.to_html(config={'responsive': True})


def generate_sales_by_category_chart(event=None):
    """Générer un graphique Plotly: Revenu par catégorie de billet"""
    sales = sales_by_ticket_category(event)
    
    if not sales:
        return None
    
    fig = go.Figure(data=[
        go.Pie(
            labels=list(sales.keys()),
            values=list(sales.values()),
            hovertemplate="<b>%{label}</b><br>Revenu: %{value:.2f} €<extra></extra>",
        )
    ])
    
    fig.update_layout(
        title="Répartition des Revenus par Type de Billet",
        template="plotly_white",
        height=400
    )
    
    return fig.to_html(config={'responsive': True})


def generate_sales_timeline_chart(organizer=None, days=30):
    """Générer un graphique Plotly: Évolution des ventes"""
    timeline = sales_timeline(organizer, days)
    
    if not timeline:
        return None
    
    dates = [str(d) for d in timeline.keys()]
    amounts = list(timeline.values())
    
    fig = go.Figure(data=[
        go.Scatter(
            x=dates,
            y=amounts,
            mode='lines+markers',
            name='Ventes',
            line=dict(color='#28a745', width=2),
            marker=dict(size=8),
            hovertemplate="<b>%{x}</b><br>Ventes: %{y:.2f} €<extra></extra>",
        )
    ])
    
    fig.update_layout(
        title=f"Évolution des Ventes ({days} derniers jours)",
        xaxis_title="Date",
        yaxis_title="Montant (€)",
        hovermode='x unified',
        template="plotly_white",
        height=400
    )
    
    return fig.to_html(config={'responsive': True})


def get_organizer_statistics(organizer):
    """Récupérer toutes les statistiques pour un organizer"""
    events = Event.objects.filter(organizer=organizer)
    total_events = events.count()
    published_events = events.filter(status='PUBLISHED').count()
    
    reservations = Reservation.objects.filter(ticket__event__organizer=organizer)
    total_reservations = reservations.count()
    paid_reservations = reservations.filter(payment__status='COMPLETED').count()
    
    total_revenue = Payment.objects.filter(
        status='COMPLETED',
        reservation__ticket__event__organizer=organizer
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    return {
        'total_events': total_events,
        'published_events': published_events,
        'total_reservations': total_reservations,
        'paid_reservations': paid_reservations,
        'total_revenue': total_revenue,
        'sales_by_event': sales_by_event(organizer),
        'sales_timeline': sales_timeline(organizer),
        'chart_by_event': generate_sales_by_event_chart(organizer),
        'chart_timeline': generate_sales_timeline_chart(organizer),
    }