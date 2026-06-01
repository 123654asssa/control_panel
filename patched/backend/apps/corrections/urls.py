from django.urls import path
from . import views

app_name = 'corrections'
urlpatterns = [
    path('', views.correction_list, name='list'),
    path('create/', views.correction_create, name='create'),
    path('<int:pk>/', views.correction_detail, name='detail'),
    path('<int:pk>/approve/', views.correction_approve, name='approve'),
    path('<int:pk>/apply-domain/', views.correction_apply_domain, name='apply_domain'),
    path('<int:pk>/reject/', views.correction_reject, name='reject'),
]
