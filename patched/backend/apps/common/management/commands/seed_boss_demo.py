from decimal import Decimal
from datetime import timedelta
import secrets
import string

from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, UserProfile
from apps.employees.models import Employee, TelegramAccount
from apps.catalog.models import Unit, Product, ProductAlias
from apps.warehouses.models import Warehouse
from apps.stock.models import StockEntry, StockOutput
from apps.stock.services import prepare_entry, approve_entry, prepare_output
from apps.partners.models import Partner, PartnerAlias
from apps.finance.models import MoneyTransaction
from apps.finance.services import prepare_money_transaction, approve_money_transaction
from apps.sales.models import Sale
from apps.sales.services import prepare_sale, approve_sale
from apps.debts.models import Debt, DebtPayment
from apps.approvals.services import sync_approval

try:
    from apps.data_quality.models import DuplicateCandidate, ValidationWarning, DataQualityRule
except Exception:
    DuplicateCandidate = ValidationWarning = DataQualityRule = None

def _random_demo_password(length=16):
    alphabet = string.ascii_letters + string.digits + '!@#$%+='
    return ''.join(secrets.choice(alphabet) for _ in range(length))

class Command(BaseCommand):
    help = 'Boshliqqa ko‘rsatish uchun demo ma’lumotlarni yaratadi.'

    def add_arguments(self, parser):
        parser.add_argument('--admin-username', default='admin')
        parser.add_argument('--admin-password', default='', help='Demo admin paroli. Bo‘sh qoldirilsa random yaratiladi.')
        parser.add_argument('--telegram-id', default='123456789', help='Demo omborchi Telegram ID')

    @transaction.atomic
    def handle(self, *args, **opts):
        for cmd in ['seed_phase2', 'seed_phase3', 'seed_phase6', 'phase12_seed_security', 'phase14_seed_data_quality']:
            try:
                call_command(cmd, verbosity=0)
            except Exception as exc:
                self.stdout.write(self.style.WARNING(f'{cmd} o‘tkazib yuborildi: {exc}'))

        admin_password = opts['admin_password'] or _random_demo_password()
        admin = self._admin(opts['admin_username'], admin_password)
        employees = self._employees(opts['telegram_id'])
        units = {u.code: u for u in Unit.objects.all()}
        products = self._products(units)
        warehouses = self._warehouses(employees)
        partners = self._partners()

        self._approved_stock_entries(admin, employees, units, products, warehouses, partners)
        self._pending_stock_and_high_value(employees, units, products, warehouses)
        self._sales_and_debts(admin, employees, units, products, warehouses, partners)
        self._money_and_payments(admin, employees, partners)
        self._data_quality_examples(products, partners)

        for cmd in ['sync_phase7_approvals', 'phase10_refresh_snapshots', 'phase13_run_health_check', 'phase14_scan_data_quality']:
            try:
                call_command(cmd, verbosity=0)
            except Exception as exc:
                self.stdout.write(self.style.WARNING(f'{cmd} o‘tkazib yuborildi: {exc}'))

        self.stdout.write(self.style.SUCCESS('✅ Boss demo tayyor.'))
        self.stdout.write(self.style.SUCCESS(f"Login: {opts['admin_username']} / {admin_password}"))
        self.stdout.write(self.style.WARNING('DIQQAT: bu demo parolni productionda ishlatmang, darhol almashtiring.'))
        self.stdout.write('Ochish: http://127.0.0.1:8000')
        self.stdout.write('Ko‘rsatish: /, /reports/, /approvals/, /stock/entries/, /sales/, /finance/, /debts/, /data-quality/')

    def _admin(self, username, password):
        user, created = User.objects.get_or_create(username=username, defaults={
            'is_staff': True, 'is_superuser': True, 'first_name': 'Mirolim', 'last_name': 'Admin'
        })
        if created or not user.check_password(password):
            user.is_staff = True
            user.is_superuser = True
            user.set_password(password)
            user.save()
        role = Role.objects.filter(code='super_admin').first()
        if role:
            UserProfile.objects.get_or_create(user=user, defaults={'role': role, 'language': 'uz'})
        return user

    def _employees(self, telegram_id):
        roles = {r.code: r for r in Role.objects.all()}
        rows = [
            ('Ali Omborchi DEMO', 'storekeeper', '+998901110101', 'Omborchi'),
            ('Vali Ishlab chiqarish DEMO', 'production_manager', '+998901110102', 'Ishlab chiqarish mas’uli'),
            ('Hasan Hisobchi DEMO', 'accountant', '+998901110103', 'Hisobchi'),
            ('Dilshod Savdo DEMO', 'sales_manager', '+998901110104', 'Savdo mas’uli'),
            ('Boshliq DEMO', 'boss', '+998901110105', 'Boshliq'),
        ]
        res = {}
        for name, role_code, phone, pos in rows:
            emp, _ = Employee.objects.update_or_create(full_name=name, defaults={
                'phone': phone, 'position': pos, 'role': roles.get(role_code), 'language': 'uz',
                'can_use_bot': True, 'can_use_web': role_code in ['boss', 'accountant'], 'note': 'DEMO'
            })
            res[role_code] = emp
        TelegramAccount.objects.update_or_create(
            employee=res['storekeeper'], defaults={'telegram_id': int(telegram_id), 'username': 'demo_storekeeper', 'is_allowed': True}
        )
        return res

    def _products(self, units):
        kg = units.get('kg')
        if kg and not Product.objects.filter(name_uz='Bug‘doy premium DEMO').exists():
            p = Product.objects.create(
                name_uz='Bug‘doy premium DEMO', name_ru='Пшеница премиум DEMO', type='raw_material', default_unit=kg,
                min_stock_quantity=Decimal('5000'), min_reasonable_price=Decimal('3000'), max_reasonable_price=Decimal('5000'), note='DEMO'
            )
            ProductAlias.objects.get_or_create(product=p, alias='bugdoy demo')
            ProductAlias.objects.get_or_create(product=p, alias='Пшеница demo')
        return {p.name_uz: p for p in Product.objects.all()}

    def _warehouses(self, employees):
        wh1, _ = Warehouse.objects.update_or_create(name='DEMO 1-ombor', defaults={'type':'raw_material','responsible_employee':employees['storekeeper'],'note':'DEMO'})
        wh2, _ = Warehouse.objects.update_or_create(name='DEMO tayyor mahsulot ombori', defaults={'type':'finished_goods','responsible_employee':employees['production_manager'],'note':'DEMO'})
        tmp, _ = Warehouse.objects.update_or_create(name='DEMO mashina usti / vaqtinchalik joy', defaults={'type':'temporary','responsible_employee':employees['storekeeper'],'note':'DEMO'})
        return {'raw': wh1, 'finished': wh2, 'tmp': tmp}

    def _partners(self):
        ali, _ = Partner.objects.update_or_create(name='Ali Agro DEMO', defaults={'type':'supplier','phone':'+998901234567','inn':'123456789','note':'DEMO yetkazib beruvchi'})
        hasan, _ = Partner.objects.update_or_create(name='Hasan Market DEMO', defaults={'type':'customer','phone':'+998909876543','inn':'987654321','note':'DEMO mijoz'})
        both, _ = Partner.objects.update_or_create(name='Baraka Trade DEMO', defaults={'type':'both','phone':'+998901112233','inn':'112233445','note':'DEMO mijoz+supplier'})
        PartnerAlias.objects.get_or_create(partner=ali, alias='ali-agro demo')
        PartnerAlias.objects.get_or_create(partner=hasan, alias='HasanMarket demo')
        return {'supplier': ali, 'customer': hasan, 'both': both}

    def _approved_stock_entries(self, admin, employees, units, products, warehouses, partners):
        kg = units.get('kg')
        bugdoy = products.get('Bug‘doy') or products.get('Bug‘doy premium DEMO')
        arpa = products.get('Arpa') or bugdoy
        if not kg or not bugdoy:
            return
        rows = [
            ('DEMO-KR-BUGDOY-001', bugdoy, Decimal('30000'), Decimal('3800'), Decimal('50000000'), 'partial', partners['supplier'].name),
            ('DEMO-KR-ARPA-001', arpa, Decimal('12000'), Decimal('2500'), Decimal('30000000'), 'cash', partners['both'].name),
        ]
        for num, product, qty, price, paid, paytype, supplier in rows:
            if StockEntry.objects.filter(entry_number=num).exists():
                continue
            entry = StockEntry(entry_number=num, supplier_name=supplier, warehouse=warehouses['raw'], product=product,
                quantity=qty, unit=kg, base_unit=product.default_unit, price_per_unit=price, paid_amount=paid,
                payment_type=paytype, currency='UZS', vehicle_number='01A777AA', driver_name='Demo haydovchi',
                document_number=f'NKL-{num}', humidity_percent=Decimal('12.5'), comment='DEMO tasdiqlangan kirim',
                employee=employees['storekeeper'], status='pending')
            prepare_entry(entry); entry.save(); approve_entry(entry, admin)

    def _pending_stock_and_high_value(self, employees, units, products, warehouses):
        kg = units.get('kg')
        bugdoy = products.get('Bug‘doy') or products.get('Bug‘doy premium DEMO')
        if not kg or not bugdoy:
            return
        if not StockEntry.objects.filter(entry_number='DEMO-KR-HIGH-001').exists():
            entry = StockEntry(entry_number='DEMO-KR-HIGH-001', supplier_name='Katta summa supplier DEMO',
                warehouse=warehouses['raw'], product=bugdoy, quantity=Decimal('80000'), unit=kg, base_unit=bugdoy.default_unit,
                price_per_unit=Decimal('3900'), paid_amount=Decimal('0'), payment_type='debt', currency='UZS',
                document_number='', comment='DEMO katta summa: hujjat bo‘lmaguncha tasdiqlanmaydi',
                employee=employees['storekeeper'], status='pending')
            prepare_entry(entry); entry.save(); sync_approval('stock_entry', entry)
        if not StockOutput.objects.filter(output_number='DEMO-CH-PENDING-001').exists():
            out = StockOutput(output_number='DEMO-CH-PENDING-001', warehouse=warehouses['raw'], product=bugdoy,
                quantity=Decimal('1500'), unit=kg, base_unit=bugdoy.default_unit, output_type='production',
                receiver_name='Vali ishlab chiqarish', purpose='DEMO ishlab chiqarishga berish', comment='DEMO pending chiqim',
                employee=employees['storekeeper'], status='pending')
            prepare_output(out); out.save(); sync_approval('stock_output', out)

    def _sales_and_debts(self, admin, employees, units, products, warehouses, partners):
        kg = units.get('kg')
        bugdoy = products.get('Bug‘doy') or products.get('Bug‘doy premium DEMO')
        if not kg or not bugdoy:
            return
        if not Sale.objects.filter(sale_number='DEMO-SV-001').exists():
            sale = Sale(sale_number='DEMO-SV-001', customer=partners['customer'], sale_type='partial_sale',
                source_warehouse=warehouses['raw'], product=bugdoy, quantity=Decimal('5000'), unit=kg,
                base_unit=bugdoy.default_unit, price_per_unit=Decimal('4300'), paid_amount=Decimal('8000000'),
                currency='UZS', payment_type='partial', payment_method='cash', due_date=timezone.localdate()+timedelta(days=10),
                employee=employees['sales_manager'], status='pending', comment='DEMO qisman to‘lovli savdo')
            prepare_sale(sale); sale.save(); approve_sale(sale, admin)
        if not Sale.objects.filter(sale_number='DEMO-SV-PENDING-002').exists():
            sale = Sale(sale_number='DEMO-SV-PENDING-002', customer=partners['both'], sale_type='debt_sale',
                source_warehouse=warehouses['raw'], product=bugdoy, quantity=Decimal('3000'), unit=kg,
                base_unit=bugdoy.default_unit, price_per_unit=Decimal('4400'), paid_amount=Decimal('0'),
                currency='UZS', payment_type='debt', payment_method='cash', due_date=timezone.localdate()+timedelta(days=15),
                employee=employees['storekeeper'], status='pending', comment='DEMO turgan joyida nasiya savdo')
            prepare_sale(sale); sale.save(); sync_approval('sale', sale)

    def _money_and_payments(self, admin, employees, partners):
        if not MoneyTransaction.objects.filter(transaction_number='DEMO-PK-001').exists():
            tx = MoneyTransaction(transaction_number='DEMO-PK-001', type='money_in', amount=Decimal('7000000'),
                currency='UZS', payment_method='cash', partner=partners['customer'], employee=employees['storekeeper'],
                description='DEMO mijozdan pul oldim', comment='DEMO pul kirim', status='pending')
            prepare_money_transaction(tx); tx.save(); approve_money_transaction(tx, admin)
        if not MoneyTransaction.objects.filter(transaction_number='DEMO-PCH-PENDING-001').exists():
            tx = MoneyTransaction(transaction_number='DEMO-PCH-PENDING-001', type='money_out', amount=Decimal('12000000'),
                currency='UZS', payment_method='bank', partner=partners['supplier'], employee=employees['accountant'],
                description='DEMO yetkazib beruvchiga pul berdim', comment='DEMO pending pul chiqim', status='pending')
            prepare_money_transaction(tx); tx.save(); sync_approval('money_transaction', tx)
        debt = Debt.objects.filter(status__in=['open','partial']).first()
        if debt and not DebtPayment.objects.filter(comment__icontains='DEMO qarz yopish pending').exists():
            amount = min(Decimal('3000000'), Decimal(str(debt.remaining_amount or 0)))
            if amount > 0:
                pay = DebtPayment(debt=debt, amount=amount, currency=debt.currency, payment_method='cash', employee=employees['accountant'], status='pending', comment='DEMO qarz yopish pending')
                pay.save(); sync_approval('debt_payment', pay)

    def _data_quality_examples(self, products, partners):
        if DataQualityRule:
            DataQualityRule.objects.get_or_create(name='DEMO mahsulot dubl tekshirish', rule_type='product_duplicate', defaults={'is_active': True, 'severity': 'warning', 'message_uz': 'Mahsulot nomi mavjud mahsulotga o‘xshaydi.'})
        if DuplicateCandidate:
            bugdoy = products.get('Bug‘doy') or products.get('Bug‘doy premium DEMO')
            if bugdoy:
                DuplicateCandidate.objects.get_or_create(entity_type='product', normalized_name='bugdoy', existing_model='catalog.Product', existing_id=bugdoy.id, defaults={'candidate_name':'BUGDOY', 'existing_name':str(bugdoy), 'similarity_score':Decimal('0.95'), 'reason':'DEMO: katta-kichik harf va apostrof farqi'})
            ali = partners.get('supplier')
            if ali:
                DuplicateCandidate.objects.get_or_create(entity_type='partner', normalized_name='aliagro', existing_model='partners.Partner', existing_id=ali.id, defaults={'candidate_name':'Ali-Agro', 'existing_name':str(ali), 'similarity_score':Decimal('0.91'), 'reason':'DEMO: firma nomi o‘xshash'})
        if ValidationWarning:
            ValidationWarning.objects.get_or_create(entity_type='stock_entry', entity_id=None, code='demo_high_value_document', defaults={'severity':'high','title':'DEMO katta summa hujjat nazorati','message':'250 000 000 so‘mdan yuqori operatsiyada hujjat majburiy.','source':'system'})
