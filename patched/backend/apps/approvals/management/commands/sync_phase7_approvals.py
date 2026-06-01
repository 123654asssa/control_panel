from django.core.management.base import BaseCommand
from apps.approvals.services import ENTITY_CONFIG, get_model_for, sync_approval

class Command(BaseCommand):
    help = 'Phase 7: existing pending records uchun Approval yozuvlarini yaratadi.'

    def handle(self, *args, **options):
        total = 0
        for entity_type in ENTITY_CONFIG:
            try:
                model = get_model_for(entity_type)
            except Exception as exc:
                self.stdout.write(self.style.WARNING(f'{entity_type}: model topilmadi: {exc}'))
                continue
            qs = model.objects.filter(status='pending') if hasattr(model, 'status') else model.objects.none()
            count = 0
            for obj in qs.iterator():
                sync_approval(entity_type, obj)
                count += 1
            total += count
            self.stdout.write(f'{entity_type}: {count} pending sync')
        self.stdout.write(self.style.SUCCESS(f'Phase 7 approvals sync done. Total: {total}'))
