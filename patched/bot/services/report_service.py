from services.django_setup import setup_django
setup_django()

from apps.reports.services import get_dashboard_metrics, resolve_period


def short_report(period_key='today'):
    period = resolve_period(period_key)
    m = get_dashboard_metrics(period)
    return (
        f"📊 Control Panel — {period.label}\n"
        f"Xomashyo kirim: {m['stock_in_qty']}\n"
        f"Xomashyo chiqim: {m['stock_out_qty']}\n"
        f"Savdo: {m['sales_amount']}\n"
        f"Pul kirim: {m['money_in']}\n"
        f"Pul chiqim: {m['money_out']}\n"
        f"Bizga qarz: {m['they_owe']}\n"
        f"Bizning qarz: {m['we_owe']}\n"
        f"Tasdiq kutilmoqda: {m['pending_approvals']}\n"
        f"Katta summa: {m['high_value_approvals']}"
    )
