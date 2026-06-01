from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ErrorFilterForm, ResolveErrorForm
from .models import ErrorEvent, HealthCheckRun, ServiceStatus, SystemMetricSnapshot
from .services import run_health_check


def _can_manage_monitoring(user):
    return getattr(user, 'is_superuser', False) or getattr(user, 'is_staff', False)


@login_required
@permission_required('view_monitoring')
def home(request):
    latest_run = HealthCheckRun.objects.first()
    services = ServiceStatus.objects.all().order_by('name')
    latest_metric = SystemMetricSnapshot.objects.first()
    open_errors = ErrorEvent.objects.filter(status=ErrorEvent.STATUS_OPEN)
    error_summary = open_errors.values('severity').annotate(total=Count('id')).order_by('severity')
    recent_errors = open_errors.order_by('-last_seen_at')[:10]
    return render(request, 'monitoring/home.html', {
        'latest_run': latest_run,
        'services': services,
        'latest_metric': latest_metric,
        'error_summary': error_summary,
        'recent_errors': recent_errors,
        'can_manage': _can_manage_monitoring(request.user),
    })


@login_required
@permission_required('view_monitoring')
def errors(request):
    form = ErrorFilterForm(request.GET or None)
    qs = ErrorEvent.objects.all()
    if form.is_valid():
        status = form.cleaned_data.get('status')
        severity = form.cleaned_data.get('severity')
        source = form.cleaned_data.get('source')
        q = form.cleaned_data.get('q')
        if status:
            qs = qs.filter(status=status)
        if severity:
            qs = qs.filter(severity=severity)
        if source:
            qs = qs.filter(source=source)
        if q:
            qs = qs.filter(title__icontains=q) | qs.filter(message__icontains=q) | qs.filter(path__icontains=q)
    paginator = Paginator(qs.order_by('-last_seen_at'), 50)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'monitoring/errors.html', {'form': form, 'page_obj': page_obj})


@login_required
@permission_required('view_monitoring')
def error_detail(request, pk):
    event = get_object_or_404(ErrorEvent, pk=pk)
    form = ResolveErrorForm()
    return render(request, 'monitoring/error_detail.html', {'event': event, 'form': form, 'can_manage': _can_manage_monitoring(request.user)})


@login_required
@require_POST
@permission_required('manage_monitoring')
def update_error_status(request, pk):
    event = get_object_or_404(ErrorEvent, pk=pk)
    if not _can_manage_monitoring(request.user):
        return redirect('monitoring_error_detail', pk=event.pk)
    form = ResolveErrorForm(request.POST)
    if form.is_valid():
        event.status = form.cleaned_data['action']
        event.resolution_note = form.cleaned_data.get('note') or ''
        event.resolved_by = request.user
        event.resolved_at = timezone.now()
        event.save(update_fields=['status', 'resolution_note', 'resolved_by', 'resolved_at'])
    return redirect('monitoring_error_detail', pk=event.pk)


@login_required
@require_POST
@permission_required('manage_monitoring')
def run_check(request):
    if _can_manage_monitoring(request.user):
        run_health_check()
    return redirect('monitoring_home')


@login_required
@permission_required('view_monitoring')
def metrics(request):
    qs = SystemMetricSnapshot.objects.all().order_by('-created_at')[:100]
    return render(request, 'monitoring/metrics.html', {'snapshots': qs})
