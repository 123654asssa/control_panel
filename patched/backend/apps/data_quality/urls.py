from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='data_quality_home'),
    path('duplicates/', views.duplicates, name='data_quality_duplicates'),
    path('duplicates/<int:pk>/', views.duplicate_detail, name='data_quality_duplicate_detail'),
    path('warnings/', views.warnings, name='data_quality_warnings'),
    path('warnings/<int:pk>/', views.warning_detail, name='data_quality_warning_detail'),
    path('rules/', views.rules, name='data_quality_rules'),
]
