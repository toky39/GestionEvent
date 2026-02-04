# reservations/urls.py
from django.urls import path
from . import views

app_name = 'reservations'

urlpatterns = [
    path('reserve/<int:ticket_id>/', views.reserve_ticket_view, name='reserve_ticket'),
    path('payment/<str:reservation_id>/', views.payment_view, name='payment'),
    path('detail/<str:reservation_id>/', views.reservation_detail_view, name='reservation_detail'),
    path('my-reservations/', views.my_reservations, name='my_reservations'),
    path('download/<str:reservation_id>/', views.download_ticket, name='download_ticket'),
    path('cancel/<str:reservation_id>/', views.cancel_reservation, name='cancel_reservation'),
    path('check-in/<str:reservation_id>/', views.check_in_reservation, name='check_in'),
    path('review/<int:event_id>/', views.add_review, name='add_review'),
    
    # API REST
    path('api/reserve/', views.reserve_ticket, name='api_reserve'),
    path('api/stats/', views.sales_stats, name='api_stats'),
    path('api/check-in/', views.api_check_in, name='api_check_in'),
]