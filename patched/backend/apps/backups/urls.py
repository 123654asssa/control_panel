from django.urls import path
from . import views

urlpatterns = [
    path('', views.backup_home, name='backup_home'),
    path('database/manual/', views.manual_database_backup, name='backup_manual_database'),
    path('full/manual/', views.manual_full_backup, name='backup_manual_full'),
    path('cleanup/', views.cleanup_backups, name='backup_cleanup'),
    path('<int:pk>/download/', views.download_backup, name='backup_download'),
    path('<int:pk>/delete-file/', views.delete_backup_file, name='backup_delete_file'),
]
