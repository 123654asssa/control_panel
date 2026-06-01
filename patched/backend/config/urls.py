from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.accounts import views as account_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', account_views.dashboard, name='dashboard'),
    path('login/', account_views.CustomLoginView.as_view(), name='login'),
    path('logout/', account_views.logout_view, name='logout'),

    path('employees/', include('apps.employees.urls')),
    path('audit/', include('apps.audit.urls')),
    path('settings/', include('apps.settings_panel.urls')),
    path('backups/', include('apps.backups.urls')),
    path('catalog/', include('apps.catalog.urls')),
    path('warehouses/', include('apps.warehouses.urls')),
    path('stock/', include('apps.stock.urls')),
    path('documents/', include('apps.documents.urls')),
    path('partners/', include('apps.partners.urls')),
    path('finance/', include('apps.finance.urls')),
    path('debts/', include('apps.debts.urls')),
    path('sales/', include('apps.sales.urls')),
    path('approvals/', include('apps.approvals.urls')),
    path('corrections/', include('apps.corrections.urls')),
    path('reports/', include('apps.reports.urls')),
    path('security/', include('apps.security.urls')),
    path('monitoring/', include('apps.monitoring.urls')),
    path('data-quality/', include('apps.data_quality.urls')),
]

# Custom error handlers
handler400 = 'config.error_views.bad_request'
handler403 = 'config.error_views.permission_denied'
handler404 = 'config.error_views.page_not_found'
handler500 = 'config.error_views.server_error'

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
