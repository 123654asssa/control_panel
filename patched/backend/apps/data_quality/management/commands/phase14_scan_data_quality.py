from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.data_quality.services import scan_partners_for_duplicates, scan_products_for_duplicates


class Command(BaseCommand):
    help = 'Mahsulot va hamkorlar bo‘yicha dubl/alias tekshiruvini ishga tushiradi.'

    def add_arguments(self, parser):
        parser.add_argument('--threshold', default='0.82')

    def handle(self, *args, **options):
        threshold = Decimal(str(options['threshold']))
        product_count = scan_products_for_duplicates(threshold)
        partner_count = scan_partners_for_duplicates(threshold)
        self.stdout.write(self.style.SUCCESS(f'Scan done. Product candidates: {product_count}, Partner candidates: {partner_count}'))
