from django.urls import path
from . import views

urlpatterns = [
    path('', views.debt_list, name='debt_list'),
    path('overdue/', views.overdue_debts, name='debt_overdue'),
    path('<int:pk>/', views.debt_detail, name='debt_detail'),
    path('payments/<int:pk>/approve/', views.debt_payment_approve, name='debt_payment_approve'),
]
