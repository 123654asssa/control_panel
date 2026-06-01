from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='monitoring_home'),
    path('errors/', views.errors, name='monitoring_errors'),
    path('errors/<int:pk>/', views.error_detail, name='monitoring_error_detail'),
    path('errors/<int:pk>/status/', views.update_error_status, name='monitoring_error_status'),
    path('run-check/', views.run_check, name='monitoring_run_check'),
    path('metrics/', views.metrics, name='monitoring_metrics'),
]
