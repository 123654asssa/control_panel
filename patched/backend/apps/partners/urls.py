from django.urls import path
from . import views

urlpatterns = [
    path('', views.partner_list, name='partner_list'),
    path('create/', views.partner_create, name='partner_create'),
    path('<int:pk>/', views.partner_detail, name='partner_detail'),
]
