# users/urls.py
from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('statistics/', views.organizer_statistics, name='organizer_statistics'),
    path('upgrade-organizer/', views.upgrade_to_organizer, name='upgrade_to_organizer'),
    path('users-management/', views.users_management, name='users_management'),
    path('users/<int:user_id>/change-role/', views.change_user_role, name='change_user_role'),
    path('api/register/', views.register_api, name='api_register'),
    path('api/login/', views.login_api, name='api_login'),
    path('api/profile/', views.profile_api, name='api_profile'),
]