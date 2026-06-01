from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from .models import DailySummary, DashboardCache, DebtSnapshot, MonthlySummary, ReportExportJob, WarehouseSnapshot

INCOME_TYPES = ['money_in', 'debt_payment_received', 'sale_payment', 'refund']
OUTCOME_TYPES = ['money_out', 'debt_payment_paid', 'purchase_payment', 'expense']


@dataclass(frozen=True)
class Period:
    key: str
    label: str
    start_date: date
    end_date: date

    @property
    def start_dt(self):
        return timezone.make_aware(datetime.combine(self.start_date, time.min))

    @property
    def end_dt_exclusive(self):
        return timezone.make_aware(datetime.combine(self.end_date + timedelta(days=1), time.min))


def _to_date(value: str | None) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except Exception:
        return None


def resolve_period(period_key: str = 'today', start: str | None = None, end: str | None = None) -> Period:
    today = timezone.localdate()
    if period_key == 'custom':
        s = _to_date(start) or today
        e = _to_date(end) or s
        if e < s:
            s, e = e, s
        return Period('custom', f'{s:%d.%m.%Y} — {e:%d.%m.%Y}', s, e)
    if period_key == 'yesterday':
        d = today - timedelta(days=1)
        return Period('yesterday', 'Kecha', d, d)
    if period_key == 'week':
        s = today - timedelta(days=today.weekday())
        return Period('week', 'Shu hafta', s, today)
    if period_key == 'month':
        return Period('month', 'Shu oy', today.replace(day=1), today)
    if period_key == 'quarter':
        month = ((today.month - 1) // 3) * 3 + 1
        return Period('quarter', 'Shu chorak', today.replace(month=month, day=1), today)
    if period_key == 'year':
        return Period('year', 'Shu yil', today.replace(month=1, day=1), today)
    return Period('today', 'Bugun', today, today)


def _period_filter(period: Period, field: str = 'created_at') -> Dict[str, Any]:
    return {f'{field}__gte': period.start_dt, f'{field}__lt': period.end_dt_exclusive}


def _sum(qs, field: str) -> Decimal:
    try:
        value = qs.aggregate(total=Sum(field)).get('total')
        return value or Decimal('0')
    except Exception:
        return Decimal('0')


def _safe_count(qs) -> int:
    try:
        return qs.count()
    except Exception:
        return 0


def money(value: Any) -> Decimal:
    try:
        return Decimal(str(value or 0))
    except Exception:
        return Decimal('0')


def decimal_to_json(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: decimal_to_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [decimal_to_json(v) for v in value]
    return value


def get_dashboard_metrics(period: Period) -> Dict[str, Any]:
    metrics: Dict[str, Any] = {
        'period': period,
        'stock_in_qty': Decimal('0'),
        'stock_out_qty': Decimal('0'),
        'stock_in_amount': Decimal('0'),
        'sales_amount': Decimal('0'),
        'sales_paid': Decimal('0'),
        'sales_debt': Decimal('0'),
        'money_in': Decimal('0'),
        'money_out': Decimal('0'),
        'they_owe': Decimal('0'),
        'we_owe': Decimal('0'),
        'overdue_debts': 0,
        'pending_approvals': 0,
        'high_value_approvals': 0,
        'pending_corrections': 0,
        'employees_active': 0,
    }
    try:
        from apps.stock.models import StockEntry, StockOutput
        entry_qs = StockEntry.objects.filter(status='approved', **_period_filter(period))
        output_qs = StockOutput.objects.filter(status='approved', **_period_filter(period))
        metrics['stock_in_qty'] = _sum(entry_qs, 'base_quantity')
        metrics['stock_out_qty'] = _sum(output_qs, 'base_quantity')
        metrics['stock_in_amount'] = _sum(entry_qs, 'total_amount')
    except Exception:
        pass
    try:
        from apps.sales.models import Sale
        sales_qs = Sale.objects.filter(status='approved', **_period_filter(period))
        metrics['sales_amount'] = _sum(sales_qs, 'total_amount')
        metrics['sales_paid'] = _sum(sales_qs, 'paid_amount')
        metrics['sales_debt'] = _sum(sales_qs, 'debt_amount')
    except Exception:
        pass
    try:
        from apps.finance.models import MoneyTransaction
        money_qs = MoneyTransaction.objects.filter(status='approved', **_period_filter(period))
        metrics['money_in'] = _sum(money_qs.filter(type__in=INCOME_TYPES), 'amount')
        metrics['money_out'] = _sum(money_qs.filter(type__in=OUTCOME_TYPES), 'amount')
    except Exception:
        pass
    try:
        from apps.debts.models import Debt
        debts = Debt.objects.exclude(status__in=['closed', 'cancelled'])
        metrics['they_owe'] = _sum(debts.filter(debt_type='they_owe'), 'remaining_amount')
        metrics['we_owe'] = _sum(debts.filter(debt_type='we_owe'), 'remaining_amount')
        metrics['overdue_debts'] = debts.filter(due_date__lt=timezone.localdate()).count()
    except Exception:
        pass
    try:
        from apps.approvals.models import Approval
        metrics['pending_approvals'] = Approval.objects.filter(status='pending').count()
        metrics['high_value_approvals'] = Approval.objects.filter(status='pending', is_high_value=True).count()
    except Exception:
        pass
    try:
        from apps.corrections.models import CorrectionRequest
        metrics['pending_corrections'] = CorrectionRequest.objects.filter(status='pending').count()
    except Exception:
        pass
    try:
        from apps.employees.models import Employee
        metrics['employees_active'] = Employee.objects.filter(status='active').count()
    except Exception:
        pass
    return metrics


def get_cached_dashboard_metrics(period: Period, ttl_seconds: int = 300) -> Dict[str, Any]:
    key = f'dashboard:{period.key}:{period.start_date}:{period.end_date}'
    now = timezone.now()
    cache = DashboardCache.objects.filter(cache_key=key, valid_until__gt=now).first()
    if cache and cache.payload:
        payload = cache.payload.copy()
        payload['period'] = period
        payload['from_cache'] = True
        return payload
    metrics = get_dashboard_metrics(period)
    payload = decimal_to_json({k: v for k, v in metrics.items() if k != 'period'})
    DashboardCache.objects.update_or_create(
        cache_key=key,
        defaults={
            'period_label': period.label,
            'date_from': period.start_date,
            'date_to': period.end_date,
            'payload': payload,
            'valid_until': now + timedelta(seconds=ttl_seconds),
        },
    )
    metrics['from_cache'] = False
    return metrics


def get_employee_responsibility(period: Period, limit: int = 50) -> List[Dict[str, Any]]:
    try:
        from apps.employees.models import Employee
        employees = Employee.objects.all().order_by('full_name')[:limit]
    except Exception:
        return []
    rows = []
    for emp in employees:
        row = {'employee': emp, 'money_in': Decimal('0'), 'money_out': Decimal('0'), 'stock_entries': 0, 'stock_outputs': 0, 'sales': 0, 'corrections': 0, 'pending': 0}
        try:
            from apps.finance.models import MoneyTransaction
            q = MoneyTransaction.objects.filter(employee=emp, status='approved', **_period_filter(period))
            row['money_in'] = _sum(q.filter(type__in=INCOME_TYPES), 'amount')
            row['money_out'] = _sum(q.filter(type__in=OUTCOME_TYPES), 'amount')
        except Exception:
            pass
        try:
            from apps.stock.models import StockEntry, StockOutput
            row['stock_entries'] = StockEntry.objects.filter(employee=emp, **_period_filter(period)).count()
            row['stock_outputs'] = StockOutput.objects.filter(employee=emp, **_period_filter(period)).count()
        except Exception:
            pass
        try:
            from apps.sales.models import Sale
            row['sales'] = Sale.objects.filter(employee=emp, **_period_filter(period)).count()
        except Exception:
            pass
        try:
            from apps.corrections.models import CorrectionRequest
            row['corrections'] = CorrectionRequest.objects.filter(requested_by_employee=emp, **_period_filter(period)).count()
        except Exception:
            pass
        row['balance'] = row['money_in'] - row['money_out']
        # Aliases for backward-compat with dashboard template
        row['responsibility_balance'] = row['balance']
        row['operations_count'] = row['stock_entries'] + row['stock_outputs'] + row['sales']
        rows.append(row)
    return rows


def get_warehouse_balances(limit: int = 200) -> List[Dict[str, Any]]:
    try:
        from apps.stock.models import StockLedger
        qs = StockLedger.objects.filter(status='approved').values('warehouse_id', 'warehouse__name', 'product_id', 'product__name_uz', 'base_unit__symbol').annotate(
            in_qty=Sum('base_quantity', filter=Q(direction='in')),
            out_qty=Sum('base_quantity', filter=Q(direction='out')),
        ).order_by('warehouse__name', 'product__name_uz')[:limit]
        rows = []
        for r in qs:
            rows.append({
                'warehouse_id': r['warehouse_id'],
                'warehouse': r['warehouse__name'],
                'product_id': r['product_id'],
                'product': r['product__name_uz'],
                'quantity': money(r.get('in_qty')) - money(r.get('out_qty')),
                'unit': r.get('base_unit__symbol') or '',
            })
        return rows
    except Exception:
        return []


def get_debt_rows(limit: int = 200) -> List[Dict[str, Any]]:
    try:
        from apps.debts.models import Debt
        return list(Debt.objects.exclude(status__in=['closed', 'cancelled']).select_related('partner').order_by('due_date', '-remaining_amount')[:limit])
    except Exception:
        return []


def get_sales_rows(period: Period, limit: int = 200) -> List[Any]:
    try:
        from apps.sales.models import Sale
        return list(Sale.objects.select_related('customer', 'product', 'source_warehouse').filter(**_period_filter(period)).order_by('-created_at')[:limit])
    except Exception:
        return []


def get_pending_approval_rows(limit: int = 200) -> List[Any]:
    try:
        from apps.approvals.models import Approval
        return list(Approval.objects.filter(status='pending').order_by('-created_at')[:limit])
    except Exception:
        return []


def get_report_context(period: Period) -> Dict[str, Any]:
    return {
        'period': period,
        'metrics': get_cached_dashboard_metrics(period),
        'employee_rows': get_employee_responsibility(period, limit=20),
        'warehouse_rows': get_warehouse_balances(limit=20),
        'debt_rows': get_debt_rows(limit=20),
        'sales_rows': get_sales_rows(period, limit=20),
        'approval_rows': get_pending_approval_rows(limit=20),
    }


@transaction.atomic
def refresh_daily_summary(day: date) -> DailySummary:
    period = Period('custom', f'{day:%d.%m.%Y}', day, day)
    metrics = get_dashboard_metrics(period)
    obj, _ = DailySummary.objects.update_or_create(
        date=day,
        defaults={
            'total_stock_in_qty': metrics['stock_in_qty'],
            'total_stock_out_qty': metrics['stock_out_qty'],
            'total_stock_in_amount': metrics['stock_in_amount'],
            'total_sales_amount': metrics['sales_amount'],
            'total_sales_paid': metrics['sales_paid'],
            'total_sales_debt': metrics['sales_debt'],
            'total_money_in': metrics['money_in'],
            'total_money_out': metrics['money_out'],
            'pending_approvals_count': metrics['pending_approvals'],
            'pending_corrections_count': metrics['pending_corrections'],
            'high_value_pending_count': metrics['high_value_approvals'],
            'payload': decimal_to_json({k: v for k, v in metrics.items() if k != 'period'}),
        },
    )
    return obj


@transaction.atomic
def refresh_monthly_summary(year: int, month: int) -> MonthlySummary:
    rows = DailySummary.objects.filter(date__year=year, date__month=month)
    totals = rows.aggregate(
        total_stock_in_qty=Sum('total_stock_in_qty'), total_stock_out_qty=Sum('total_stock_out_qty'),
        total_stock_in_amount=Sum('total_stock_in_amount'), total_sales_amount=Sum('total_sales_amount'),
        total_sales_paid=Sum('total_sales_paid'), total_sales_debt=Sum('total_sales_debt'),
        total_money_in=Sum('total_money_in'), total_money_out=Sum('total_money_out'),
    )
    obj, _ = MonthlySummary.objects.update_or_create(
        year=year, month=month,
        defaults={k: (v or Decimal('0')) for k, v in totals.items()} | {'payload': decimal_to_json(totals)},
    )
    return obj


@transaction.atomic
def refresh_snapshots(day: date) -> Dict[str, int]:
    WarehouseSnapshot.objects.filter(date=day).delete()
    DebtSnapshot.objects.filter(date=day).delete()
    wh_count = 0
    for row in get_warehouse_balances(limit=10000):
        WarehouseSnapshot.objects.create(
            date=day, warehouse_id=row['warehouse_id'] or 0, warehouse_name=row['warehouse'] or '',
            product_id=row['product_id'] or 0, product_name=row['product'] or '',
            quantity=row['quantity'], unit_symbol=row['unit'] or '', estimated_value=0,
        )
        wh_count += 1
    debt_count = 0
    try:
        from apps.debts.models import Debt
        grouped = Debt.objects.exclude(status__in=['closed', 'cancelled']).values('partner_id', 'partner__name').annotate(
            we_owe_amount=Sum('remaining_amount', filter=Q(debt_type='we_owe')),
            they_owe_amount=Sum('remaining_amount', filter=Q(debt_type='they_owe')),
            overdue_amount=Sum('remaining_amount', filter=Q(due_date__lt=day)),
        )
        for r in grouped:
            DebtSnapshot.objects.create(
                date=day, partner_id=r['partner_id'] or 0, partner_name=r['partner__name'] or '',
                we_owe_amount=r.get('we_owe_amount') or 0,
                they_owe_amount=r.get('they_owe_amount') or 0,
                overdue_amount=r.get('overdue_amount') or 0,
            )
            debt_count += 1
    except Exception:
        pass
    return {'warehouse_snapshots': wh_count, 'debt_snapshots': debt_count}


def create_report_export_job(user, report_type: str, fmt: str, period: Period) -> ReportExportJob:
    if fmt not in ['xlsx', 'pdf']:
        fmt = 'xlsx'
    return ReportExportJob.objects.create(
        title=f'{period.label} {report_type} hisobot', report_type=report_type,
        period_label=period.label, date_from=period.start_date, date_to=period.end_date,
        format=fmt, requested_by=user,
    )


def _safe_str(v: Any) -> str:
    if isinstance(v, Decimal):
        return f'{v:,.2f}'
    return '' if v is None else str(v)


def collect_report_payload(job: ReportExportJob) -> Dict[str, Any]:
    period = Period('export', job.period_label or 'Export', job.date_from or timezone.localdate(), job.date_to or timezone.localdate())
    return get_report_context(period)


def _export_dir() -> Path:
    base = Path(getattr(settings, 'MEDIA_ROOT', Path(settings.BASE_DIR) / 'media')) / 'reports'
    base.mkdir(parents=True, exist_ok=True)
    return base


def render_xlsx(job: ReportExportJob, payload: Dict[str, Any]) -> tuple[str, int]:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = 'Umumiy'
    metrics = payload.get('metrics', {})
    ws.append(['Control Panel hisobot', job.period_label])
    ws.append([])
    for key, label in [
        ('stock_in_qty', 'Xomashyo kirim'), ('stock_out_qty', 'Xomashyo chiqim'),
        ('sales_amount', 'Savdo jami'), ('sales_paid', 'Olingan pul'), ('sales_debt', 'Nasiya'),
        ('money_in', 'Pul kirim'), ('money_out', 'Pul chiqim'), ('they_owe', 'Bizga qarz'), ('we_owe', 'Bizning qarz'),
    ]:
        ws.append([label, _safe_str(metrics.get(key))])
    rows_count = ws.max_row

    ws2 = wb.create_sheet('Xodimlar')
    ws2.append(['Xodim', 'Pul oldi', 'Pul berdi', 'Zimmasida', 'Kirim', 'Chiqim', 'Savdo', 'Tuzatish'])
    for r in payload.get('employee_rows', []):
        ws2.append([_safe_str(r.get('employee')), r.get('money_in'), r.get('money_out'), r.get('balance'), r.get('stock_entries'), r.get('stock_outputs'), r.get('sales'), r.get('corrections')])
        rows_count += 1

    ws3 = wb.create_sheet('Ombor')
    ws3.append(['Ombor', 'Mahsulot', 'Qoldiq', 'Birlik'])
    for r in payload.get('warehouse_rows', []):
        ws3.append([r.get('warehouse'), r.get('product'), r.get('quantity'), r.get('unit')])
        rows_count += 1

    ws4 = wb.create_sheet('Qarzlar')
    ws4.append(['Hamkor', 'Turi', 'Jami', 'To‘langan', 'Qoldiq', 'Muddat', 'Status'])
    for d in payload.get('debt_rows', []):
        ws4.append([_safe_str(getattr(d, 'partner', '')), getattr(d, 'debt_type', ''), getattr(d, 'total_amount', 0), getattr(d, 'paid_amount', 0), getattr(d, 'remaining_amount', 0), _safe_str(getattr(d, 'due_date', '')), getattr(d, 'status', '')])
        rows_count += 1

    filename = f'report_{job.id}_{timezone.now():%Y%m%d_%H%M%S}.xlsx'
    path = _export_dir() / filename
    wb.save(path)
    return f'reports/{filename}', rows_count


def render_pdf(job: ReportExportJob, payload: Dict[str, Any]) -> tuple[str, int]:
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
    from reportlab.lib.styles import getSampleStyleSheet
    filename = f'report_{job.id}_{timezone.now():%Y%m%d_%H%M%S}.pdf'
    path = _export_dir() / filename
    doc = SimpleDocTemplate(str(path), pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [Paragraph('Control Panel hisobot', styles['Title']), Paragraph(job.period_label or '', styles['Normal']), Spacer(1, 12)]
    metrics = payload.get('metrics', {})
    data = [['Ko‘rsatkich', 'Qiymat']]
    for key, label in [('stock_in_qty','Xomashyo kirim'),('stock_out_qty','Xomashyo chiqim'),('sales_amount','Savdo jami'),('money_in','Pul kirim'),('money_out','Pul chiqim'),('they_owe','Bizga qarz'),('we_owe','Bizning qarz')]:
        data.append([label, _safe_str(metrics.get(key))])
    elements.append(Table(data))
    doc.build(elements)
    return f'reports/{filename}', len(data)


@transaction.atomic
def process_export_job(job: ReportExportJob) -> ReportExportJob:
    job.status = 'running'
    job.started_at = timezone.now()
    job.error_message = ''
    job.save(update_fields=['status', 'started_at', 'error_message', 'updated_at'])
    try:
        payload = collect_report_payload(job)
        if job.format == 'pdf':
            file_path, rows = render_pdf(job, payload)
        else:
            file_path, rows = render_xlsx(job, payload)
        job.file_path = file_path
        job.rows_count = rows
        job.status = 'done'
        job.finished_at = timezone.now()
    except Exception as exc:
        job.status = 'failed'
        job.error_message = str(exc)[:4000]
        job.finished_at = timezone.now()
    job.save()
    return job


def process_queued_exports(limit: int = 5) -> List[ReportExportJob]:
    jobs = list(ReportExportJob.objects.filter(status='queued').order_by('created_at')[:limit])
    return [process_export_job(job) for job in jobs]
