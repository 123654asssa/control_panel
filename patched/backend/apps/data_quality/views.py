from decimal import Decimal

from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import SmartCheckForm, DuplicateResolveForm, WarningResolveForm
from .models import DataQualityRule, DuplicateCandidate, ValidationWarning, QualityStatus
from .services import find_partner_candidates, find_product_candidates, normalize_smart


def _paginate(request, qs, per_page=30):
    return Paginator(qs, per_page).get_page(request.GET.get('page'))


@login_required
@permission_required('manage_data_quality')
def home(request):
    check_result = None
    form = SmartCheckForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        if data['entity_type'] == 'product':
            check_result = find_product_candidates(data['name'])
        else:
            check_result = find_partner_candidates(data['name'], data.get('phone', ''), data.get('inn', ''))
    ctx = {
        'form': form,
        'check_result': check_result,
        'normalized_preview': normalize_smart(request.POST.get('name', '')) if request.method == 'POST' else '',
        'pending_duplicates': DuplicateCandidate.objects.filter(status=QualityStatus.PENDING).count(),
        'open_warnings': ValidationWarning.objects.filter(status=QualityStatus.OPEN).count(),
        'rules_count': DataQualityRule.objects.filter(is_active=True).count(),
        'recent_duplicates': DuplicateCandidate.objects.all()[:8],
        'recent_warnings': ValidationWarning.objects.all()[:8],
    }
    return render(request, 'data_quality/home.html', ctx)


@login_required
@permission_required('manage_data_quality')
def duplicates(request):
    qs = DuplicateCandidate.objects.all()
    status = request.GET.get('status')
    entity = request.GET.get('entity_type')
    if status:
        qs = qs.filter(status=status)
    if entity:
        qs = qs.filter(entity_type=entity)
    return render(request, 'data_quality/duplicates.html', {'page_obj': _paginate(request, qs), 'status': status, 'entity_type': entity})


@login_required
@permission_required('manage_data_quality')
def duplicate_detail(request, pk):
    obj = get_object_or_404(DuplicateCandidate, pk=pk)
    form = DuplicateResolveForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.resolved_by = request.user
        item.resolved_at = timezone.now()
        item.save()
        return redirect('data_quality_duplicates')
    return render(request, 'data_quality/duplicate_detail.html', {'item': obj, 'form': form})


@login_required
@permission_required('manage_data_quality')
def warnings(request):
    qs = ValidationWarning.objects.all()
    status = request.GET.get('status')
    severity = request.GET.get('severity')
    if status:
        qs = qs.filter(status=status)
    if severity:
        qs = qs.filter(severity=severity)
    return render(request, 'data_quality/warnings.html', {'page_obj': _paginate(request, qs), 'status': status, 'severity': severity})


@login_required
@permission_required('manage_data_quality')
def warning_detail(request, pk):
    obj = get_object_or_404(ValidationWarning, pk=pk)
    form = WarningResolveForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.resolved_by = request.user
        item.resolved_at = timezone.now()
        item.save()
        return redirect('data_quality_warnings')
    return render(request, 'data_quality/warning_detail.html', {'item': obj, 'form': form})


@login_required
@permission_required('manage_data_quality')
def rules(request):
    return render(request, 'data_quality/rules.html', {'rules': DataQualityRule.objects.all()})
