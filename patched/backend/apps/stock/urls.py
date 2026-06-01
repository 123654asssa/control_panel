from django.urls import path
from . import views

urlpatterns = [
    path('entries/', views.entry_list, name='stock_entry_list'),
    path('entries/create/', views.entry_create, name='stock_entry_create'),
    path('entries/<int:pk>/', views.entry_detail, name='stock_entry_detail'),
    path('entries/<int:pk>/approve/', views.entry_approve, name='stock_entry_approve'),
    path('entries/<int:pk>/reject/', views.entry_reject, name='stock_entry_reject'),
    path('outputs/', views.output_list, name='stock_output_list'),
    path('outputs/create/', views.output_create, name='stock_output_create'),
    path('outputs/<int:pk>/', views.output_detail, name='stock_output_detail'),
    path('outputs/<int:pk>/approve/', views.output_approve, name='stock_output_approve'),
    path('outputs/<int:pk>/reject/', views.output_reject, name='stock_output_reject'),
    path('ledger/', views.ledger_list, name='stock_ledger'),
]
