"""Telegram bot uchun Phase 10 export/job status helper.
Bu helper web worker bilan bitta database orqali ishlaydi.
"""

def get_export_status_text(limit=5):
    try:
        from apps.reports.models import ReportExportJob
        jobs = ReportExportJob.objects.all()[:limit]
        if not jobs:
            return 'Hali export job yo‘q.'
        lines = ['📊 Oxirgi export joblar:']
        for job in jobs:
            lines.append(f'#{job.id} {job.title} — {job.status}')
        return '\n'.join(lines)
    except Exception as exc:
        return f'Export status vaqtincha ochilmadi: {exc}'
