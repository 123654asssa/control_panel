from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.catalog.models import Product, ProductAlias, Unit, UnitConversion
from apps.catalog.services import normalize_name
from apps.warehouses.models import Warehouse

class Command(BaseCommand):
    help = 'Seed Phase 3 default units, products, aliases and warehouses'

    def handle(self, *args, **options):
        kg, _ = Unit.objects.get_or_create(code='kg', defaults={'name_uz':'Kilogram','name_ru':'Килограмм','symbol':'kg','is_base':True})
        tonna, _ = Unit.objects.get_or_create(code='tonna', defaults={'name_uz':'Tonna','name_ru':'Тонна','symbol':'t','is_base':False})
        litr, _ = Unit.objects.get_or_create(code='litr', defaults={'name_uz':'Litr','name_ru':'Литр','symbol':'l','is_base':True})
        dona, _ = Unit.objects.get_or_create(code='dona', defaults={'name_uz':'Dona','name_ru':'Штука','symbol':'dona','is_base':True})
        qop, _ = Unit.objects.get_or_create(code='qop', defaults={'name_uz':'Qop','name_ru':'Мешок','symbol':'qop','is_base':False})
        UnitConversion.objects.get_or_create(from_unit=tonna, to_unit=kg, defaults={'multiplier': Decimal('1000')})
        UnitConversion.objects.get_or_create(from_unit=qop, to_unit=kg, defaults={'multiplier': Decimal('50')})
        defaults = [
            ('Bug‘doy','Пшеница','raw_material',kg,["bugdoy","bug'doy","bug’doy","BUGDOY","Бугдой","Пшеница","wheat"]),
            ('Arpa','Ячмень','raw_material',kg,['arpa','АРПА','Ячмень','barley']),
            ('Suv','Вода','raw_material',litr,['suv','вода','water']),
            ('Qop','Мешок','helper_material',dona,['qop','мешок','tara']),
            ('Un','Мука','finished_product',kg,['un','мука','flour']),
            ('Kepak','Отруби','finished_product',kg,['kepak','отруби']),
        ]
        for uz, ru, typ, unit, aliases in defaults:
            product, _ = Product.objects.get_or_create(name_uz=uz, defaults={'name_ru':ru,'type':typ,'default_unit':unit})
            for alias in aliases:
                normalized = normalize_name(alias)
                existing = ProductAlias.objects.filter(normalized_alias=normalized).first()
                if not existing:
                    ProductAlias.objects.create(alias=alias, product=product, language='ru' if any(ord(c)>127 for c in alias) else 'uz')
        for name, typ in [('1-ombor','raw_material'),('2-ombor','raw_material'),('Ishlab chiqarish oldi','production'),('Tayyor mahsulot ombori','finished_goods'),('Mashina ustida / vaqtinchalik joy','temporary')]:
            Warehouse.objects.get_or_create(name=name, defaults={'type':typ})
        self.stdout.write(self.style.SUCCESS('Phase 3 seed completed: units, products, aliases, warehouses.'))
