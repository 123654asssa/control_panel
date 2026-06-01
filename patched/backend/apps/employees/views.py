from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.accounts.models import Role
from apps.audit.models import AuditLog
from .forms import EmployeeForm, TelegramAccountForm
from .models import BotButtonPermission, Employee, TelegramAccount


def _audit(request, action, entity_type='', entity_id='', note='', new_values=None):
    AuditLog.objects.create(
        user_id_snapshot=request.user.id if request.user.is_authenticated else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else '',
        new_values=new_values,
        ip_address=request.META.get('REMOTE_ADDR') or None,
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        source='web',
        note=note,
    )

@login_required
@permission_required('manage_employees')
def employee_list(request):
    employees_qs = Employee.objects.select_related('role').order_by('full_name')
    rows = []
    for employee in employees_qs:
        try:
            telegram = employee.telegram
        except TelegramAccount.DoesNotExist:
            telegram = None
        rows.append({'employee': employee, 'telegram': telegram})
    stats = {
        'total': employees_qs.count(),
        'bot_allowed': employees_qs.filter(can_use_bot=True, telegram__is_allowed=True).count(),
        'web_allowed': employees_qs.filter(can_use_web=True).count(),
        'blocked': employees_qs.filter(status='blocked').count(),
    }
    return render(request, 'employees/list.html', {'rows': rows, 'stats': stats})

@login_required
@permission_required('manage_employees')
def employee_create(request):
    form = EmployeeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        employee = form.save()
        _audit(request, 'employee_created', 'employee', employee.id, new_values={'full_name': employee.full_name})
        messages.success(request, 'Xodim yaratildi. Endi Telegram ID biriktiring.')
        return redirect('employee_detail', pk=employee.pk)
    return render(request, 'employees/form.html', {'form': form, 'title': 'Yangi xodim qo‘shish'})

@login_required
@permission_required('manage_employees')
def employee_update(request, pk):
    employee = get_object_or_404(Employee.objects.select_related('role'), pk=pk)
    old = {'full_name': employee.full_name, 'role': employee.role_id, 'status': employee.status}
    form = EmployeeForm(request.POST or None, instance=employee)
    if request.method == 'POST' and form.is_valid():
        employee = form.save()
        _audit(request, 'employee_updated', 'employee', employee.id, new_values={
            'old': old,
            'new': {'full_name': employee.full_name, 'role': employee.role_id, 'status': employee.status},
        })
        messages.success(request, 'Xodim ma’lumotlari yangilandi.')
        return redirect('employee_detail', pk=employee.pk)
    return render(request, 'employees/form.html', {'form': form, 'employee': employee, 'title': 'Xodimni tahrirlash'})

@login_required
@permission_required('manage_employees')
def employee_detail(request, pk):
    employee = get_object_or_404(Employee.objects.select_related('role'), pk=pk)
    try:
        telegram = employee.telegram
    except TelegramAccount.DoesNotExist:
        telegram = None
    buttons = []
    if employee.role_id:
        buttons = BotButtonPermission.objects.filter(role=employee.role, is_active=True).order_by('sort_order', 'id')
    return render(request, 'employees/detail.html', {'employee': employee, 'telegram': telegram, 'buttons': buttons})

@login_required
@permission_required('manage_bot_access')
def employee_telegram_upsert(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    try:
        telegram = employee.telegram
    except TelegramAccount.DoesNotExist:
        telegram = None
    form = TelegramAccountForm(request.POST or None, instance=telegram)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            tg = form.save(commit=False)
            tg.employee = employee
            tg.save()
            _audit(request, 'telegram_account_saved', 'telegram_account', tg.id, new_values={
                'employee_id': employee.id,
                'telegram_id': tg.telegram_id,
                'is_allowed': tg.is_allowed,
            })
        messages.success(request, 'Telegram ID saqlandi. Endi xodim botdan foydalanishi mumkin.')
        return redirect('employee_detail', pk=employee.pk)
    return render(request, 'employees/telegram_form.html', {'form': form, 'employee': employee, 'telegram': telegram})

@login_required
@permission_required('manage_bot_access')
def bot_button_matrix(request):
    roles = Role.objects.order_by('name_uz')
    grouped = []
    for role in roles:
        grouped.append((role, BotButtonPermission.objects.filter(role=role).order_by('sort_order', 'id')))
    return render(request, 'employees/bot_buttons.html', {'grouped': grouped})
