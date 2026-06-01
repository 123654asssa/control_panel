from django.urls import path
from . import views

urlpatterns = [
    path('', views.employee_list, name='employee_list'),
    path('create/', views.employee_create, name='employee_create'),
    path('<int:pk>/', views.employee_detail, name='employee_detail'),
    path('<int:pk>/edit/', views.employee_update, name='employee_update'),
    path('<int:pk>/telegram/', views.employee_telegram_upsert, name='employee_telegram_upsert'),
    path('bot-buttons/', views.bot_button_matrix, name='bot_button_matrix'),
]
