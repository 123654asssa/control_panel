from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.data_quality.models import DataQualityRule


class Command(BaseCommand):
    help = 'Phase 14 Data Quality default rules seed'

    def handle(self, *args, **options):
        rules = [
            ('Mahsulot dubl tekshiruvi', 'product_duplicate', 'warning', Decimal('0.82'), 'Mahsulot nomi mavjud mahsulotga o‘xshasa, admin tasdig‘isiz yangi mahsulot ochilmaydi.'),
            ('Hamkor dubl tekshiruvi', 'partner_duplicate', 'warning', Decimal('0.82'), 'Mijoz/yetkazib beruvchi nomi, telefon yoki INN bo‘yicha dubl tekshiriladi.'),
            ('Narx chegarasi tekshiruvi', 'price_range', 'warning', Decimal('0.00'), 'Narx mahsulot uchun belgilangan odatiy chegaradan chiqsa ogohlantiriladi.'),
            ('Miqdor chegarasi tekshiruvi', 'quantity_range', 'warning', Decimal('0.00'), 'Manfiy yoki 0 miqdor bloklanadi, juda katta miqdor ogohlantiriladi.'),
            ('Katta summada hujjat majburiy', 'required_document', 'high', Decimal('0.00'), '25 000 USD yoki 250 000 000 so‘mdan yuqori operatsiyada hujjat majburiy.'),
        ]
        created = 0
        for name, rule_type, severity, threshold, msg in rules:
            _, was_created = DataQualityRule.objects.get_or_create(
                rule_type=rule_type,
                name=name,
                defaults={'severity': severity, 'threshold': threshold, 'message_uz': msg, 'is_active': True},
            )
            created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f'Data Quality rules ready. Created: {created}'))
