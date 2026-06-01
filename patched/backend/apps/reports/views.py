from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.views.decorators.http import require_POST
from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from pathlib import Path

from .models import ReportExportJob
from .services import (
    create_report_export_job,
    get_cached_dashboard_metrics,
    get_debt_rows,
    get_employee_responsibility,
    get_pending_approval_rows,
    get_report_context,
    get_sales_rows,
    get_warehouse_balances,
    process_export_job,
    resolve_period,
)


def _period_from_request(request):
    return resolve_period(
        request.GET.get('period', 'today'),
        request.GET.get('start'),
        request.GET.get('end'),
    )


@login_required
@permission_required('view_reports')
def reports_home(request):
    period = _period_from_request(request)
    context = get_report_context(period)
    context['export_jobs'] = ReportExportJob.objects.all()[:10]
    return render(request, 'reports/home.html', context)


@login_required
@permission_required('view_reports')
def employees_report(request):
    period = _period_from_request(request)
    return render(request, 'reports/employees.html', {'period': period, 'employee_rows': get_employee_responsibility(period, limit=200)})


@login_required
@permission_required('view_reports')
def warehouse_report(request):
    period = _period_from_request(request)
    return render(request, 'reports/warehouse.html', {'period': period, 'warehouse_rows': get_warehouse_balances(limit=300)})


@login_required
@permission_required('view_reports')
def finance_report(request):
    period = _period_from_request(request)
    metrics = get_cached_dashboard_metrics(period)
    return render(request, 'reports/finance.html', {'period': period, 'metrics': metrics})


@login_required
@permission_required('view_reports')
def debts_report(request):
    period = _period_from_request(request)
    return render(request, 'reports/debts.html', {'period': period, 'debt_rows': get_debt_rows(limit=300)})


@login_required
@permission_required('view_reports')
def sales_report(request):
    period = _period_from_request(request)
    return render(request, 'reports/sales.html', {'period': period, 'sales_rows': get_sales_rows(period, limit=300)})


@login_required
@permission_required('view_reports')
def approvals_report(request):
    period = _period_from_request(request)
    return render(request, 'reports/approvals.html', {'period': period, 'approval_rows': get_pending_approval_rows(limit=300)})


@login_required
@permission_required('view_reports')
def export_jobs(request):
    return render(request, 'reports/export_jobs.html', {'jobs': ReportExportJob.objects.all()[:100]})


@login_required
@require_POST
@permission_required('export_reports')
def create_export_job(request):
    period = _period_from_request(request)
    report_type = request.POST.get('report_type') or 'general'
    fmt = request.POST.get('format') or 'xlsx'
    job = create_report_export_job(request.user, report_type, fmt, period)
    if request.POST.get('process_now') == '1':
        process_export_job(job)
        if job.status == 'done':
            messages.success(request, f'Hisobot tayyor: {job.title}')
        else:
            messages.error(request, f'Hisobot tayyorlashda xato: {job.error_message}')
    else:
        messages.success(request, f'Hisobot navbatga qo‘yildi: {job.title}. Worker ishga tushganda fayl tayyorlanadi.')
    return redirect('reports_export_jobs')


@login_required
@permission_required('export_reports')
def download_export_job(request, pk):
    job = get_object_or_404(ReportExportJob, pk=pk)
    if job.status != 'done' or not job.file_path:
        raise Http404('Hisobot hali tayyor emas')
    path = Path(settings.MEDIA_ROOT) / job.file_path
    if not path.exists():
        raise Http404('Hisobot fayli topilmadi')
    return FileResponse(path.open('rb'), as_attachment=True, filename=path.name)
