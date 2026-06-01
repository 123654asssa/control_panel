from django.urls import path
from . import views

urlpatterns = [
    path('', views.reports_home, name='reports_home'),
    path('employees/', views.employees_report, name='reports_employees'),
    path('warehouse/', views.warehouse_report, name='reports_warehouse'),
    path('finance/', views.finance_report, name='reports_finance'),
    path('debts/', views.debts_report, name='reports_debts'),
    path('sales/', views.sales_report, name='reports_sales'),
    path('approvals/', views.approvals_report, name='reports_approvals'),
    path('export/', views.export_jobs, name='reports_export_jobs'),
    path('export/create/', views.create_export_job, name='reports_export_create'),
    path('export/<int:pk>/download/', views.download_export_job, name='reports_export_download'),
]
