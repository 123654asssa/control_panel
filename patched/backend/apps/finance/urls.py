from django.urls import path
from . import views

urlpatterns = [
    path('', views.money_list, name='money_list'),
    path('create/', views.money_create, name='money_create'),
    path('<int:pk>/', views.money_detail, name='money_detail'),
    path('<int:pk>/approve/', views.money_approve, name='money_approve'),
    path('<int:pk>/reject/', views.money_reject, name='money_reject'),
]
