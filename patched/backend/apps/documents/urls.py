from django.urls import path
from . import views

urlpatterns = [
    path('', views.document_list, name='document_list'),
    path('upload/<str:entity_type>/<int:entity_id>/', views.upload_for_entity, name='document_upload'),
    path('download/<int:pk>/', views.download_attachment, name='document_download'),
    path('delete/<int:pk>/', views.delete_attachment, name='document_delete'),
]
