from django.urls import path
from . import views

urlpatterns = [
    path('', views.security_home, name='security_home'),
    path('events/<int:pk>/resolve/', views.resolve_event, name='security_event_resolve'),
    path('2fa/', views.two_factor_verify, name='security_2fa_verify'),
    path('2fa/generate-test/', views.generate_my_2fa_code, name='security_2fa_generate_test'),
]
