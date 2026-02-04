from django.urls import path, include
from rest_framework import routers
from . import views

router = routers.DefaultRouter()
router.register(r'api-events', views.EventViewSet)
router.register(r'api-sessions', views.SessionViewSet)
router.register(r'api-tickets', views.TicketViewSet)

app_name = 'events'

urlpatterns = [
    path('api/', include(router.urls)),
    path('', views.EventListView.as_view(), name='event_list'),
    path('<int:pk>/', views.EventDetailView.as_view(), name='event_detail'),
    path('create/', views.EventCreateView.as_view(), name='event_create'),
    path('<int:pk>/edit/', views.EventUpdateView.as_view(), name='event_edit'),
    path('<int:pk>/delete/', views.EventDeleteView.as_view(), name='event_delete'),
    path('<int:pk>/manage/', views.manage_event, name='manage_event'),
    path('<int:pk>/confirm-cancel/', views.confirm_cancel_event, name='confirm_cancel_event'),
    path('<int:event_pk>/add-session/', views.add_session, name='add_session'),
    path('<int:event_pk>/add-ticket/', views.add_ticket, name='add_ticket'),
    path('<int:event_pk>/edit-ticket/<int:ticket_id>/', views.edit_ticket, name='edit_ticket'),
    path('<int:event_pk>/delete-ticket/<int:ticket_id>/', views.delete_ticket, name='delete_ticket'),
]