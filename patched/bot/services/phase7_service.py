from asgiref.sync import sync_to_async

@sync_to_async
def approval_summary_text():
    try:
        from apps.approvals.models import Approval
        pending = Approval.objects.filter(status='pending')
        high = pending.filter(is_high_value=True).count()
        rows = list(pending.order_by('-created_at')[:10])
        if not rows:
            return 'Tasdiq kutilayotgan operatsiya yo‘q.'
        lines = [f'Pending: {pending.count()} ta · Katta summa: {high} ta']
        for a in rows:
            lines.append(f'{a.approval_number} · {a.get_entity_type_display()} · {a.title[:80]}')
        lines.append('\nTo‘liq tasdiqlash web panelda: /approvals/')
        return '\n'.join(lines)
    except Exception as exc:
        return f'Approval summary xatosi: {exc}'

@sync_to_async
def correction_summary_text():
    try:
        from apps.corrections.models import CorrectionLedger, CorrectionRequest
        pending_count = CorrectionRequest.objects.filter(status='pending').count()
        waiting_count = CorrectionRequest.objects.filter(status='approved', requires_domain_adjustment=True).count()
        applied_count = CorrectionRequest.objects.filter(status='applied').count()
        ledger_count = CorrectionLedger.objects.count()
        rows = list(CorrectionRequest.objects.filter(status__in=['pending','approved']).order_by('-created_at')[:10])
        lines = [
            'Tuzatishlar holati:',
            f'Pending: {pending_count} ta',
            f'Domain correction kutmoqda: {waiting_count} ta',
            f'Qo‘llangan: {applied_count} ta',
            f'Ledger izlari: {ledger_count} ta',
        ]
        if rows:
            lines.append('\nOxirgi correctionlar:')
            for c in rows:
                flag = ' · ledger kerak' if c.requires_domain_adjustment else ''
                lines.append(f'{c.request_number} · {c.get_target_entity_type_display()} #{c.target_entity_id} · {c.get_status_display()}{flag}')
        lines.append('\nTo‘liq nazorat web panelda: /corrections/')
        return '\n'.join(lines)
    except Exception as exc:
        return f'Correction summary xatosi: {exc}'
