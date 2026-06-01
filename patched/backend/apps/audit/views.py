from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.shortcuts import render
from .models import AuditLog
@login_required
@permission_required('view_audit_logs')
def audit_list(request):
    logs = AuditLog.objects.all()[:100]
    return render(request, 'audit/list.html', {'logs': logs})
