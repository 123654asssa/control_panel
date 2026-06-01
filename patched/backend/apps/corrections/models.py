import secrets
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel
from apps.employees.models import Employee

TARGET_ENTITY_CHOICES = [
    ('stock_entry', 'Xomashyo kirim'),
    ('stock_output', 'Xomashyo chiqim'),
    ('sale', 'Savdo'),
    ('money_transaction', 'Pul operatsiyasi'),
    ('debt_payment', 'Qarz to‘lovi'),
    ('debt', 'Qarz'),
]

STATUS_CHOICES = [
    ('pending','Tasdiq kutilmoqda'),
    ('approved','Tasdiqlandi'),
    ('applied','Qo‘llandi'),
    ('rejected','Rad etildi'),
    ('returned','Tuzatishga qaytarildi'),
    ('cancelled','Bekor qilindi'),
]

class CorrectionRequest(TimeStampedModel):
    request_number = models.CharField(max_length=40, unique=True, blank=True)
    target_entity_type = models.CharField(max_length=80, choices=TARGET_ENTITY_CHOICES, db_index=True)
    target_entity_id = models.PositiveBigIntegerField(db_index=True)
    target_status_before = models.CharField(max_length=32, blank=True)
    requested_by_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='correction_requests')
    requested_by_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='correction_requests')
    reason = models.TextField()
    old_data = models.JSONField(default=dict, blank=True)
    new_data = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    requires_domain_adjustment = models.BooleanField(default=False, db_index=True)
    decision_comment = models.TextField(blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_corrections')
    approved_at = models.DateTimeField(null=True, blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status','created_at']),
            models.Index(fields=['target_entity_type','target_entity_id']),
            models.Index(fields=['requires_domain_adjustment','status']),
        ]

    def save(self, *args, **kwargs):
        if not self.request_number:
            stamp = timezone.now().strftime('%Y%m%d%H%M%S')
            self.request_number = f"TZ-{stamp}-{secrets.token_hex(2).upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.request_number} · {self.target_entity_type} #{self.target_entity_id}'


class CorrectionLedger(TimeStampedModel):
    """Approved yozuvlarga qo‘llangan domain correction izlari.

    Bu model eski approved hujjatni buzmaydi. Farq alohida ledger/transaction/debt
    delta sifatida yoziladi va hammasi auditda ko‘rinadi.
    """
    DOMAIN_CHOICES = [
        ('stock', 'Ombor qoldiq correction'),
        ('finance', 'Pul correction'),
        ('debt', 'Qarz correction'),
        ('meta', 'Meta/izoh correction'),
    ]
    ACTION_CHOICES = [
        ('stock_quantity_delta', 'Ombor miqdor farqi'),
        ('money_delta', 'Pul farqi'),
        ('debt_total_delta', 'Qarz jami farqi'),
        ('debt_payment_delta', 'Qarz to‘lovi farqi'),
        ('metadata_update', 'Ma’lumot/izoh yangilandi'),
    ]
    DIRECTION_CHOICES = [
        ('in', 'Kirim'),
        ('out', 'Chiqim'),
        ('increase', 'Oshirish'),
        ('decrease', 'Kamaytirish'),
        ('none', 'Yo‘q'),
    ]

    ledger_number = models.CharField(max_length=40, unique=True, blank=True)
    correction_request = models.ForeignKey(CorrectionRequest, on_delete=models.PROTECT, related_name='ledgers')
    target_entity_type = models.CharField(max_length=80, db_index=True)
    target_entity_id = models.PositiveBigIntegerField(db_index=True)
    domain = models.CharField(max_length=20, choices=DOMAIN_CHOICES, db_index=True)
    action = models.CharField(max_length=40, choices=ACTION_CHOICES, db_index=True)
    direction = models.CharField(max_length=20, choices=DIRECTION_CHOICES, default='none', db_index=True)

    # ixtiyoriy bog‘lanishlar — app import siklini kamaytirish uchun string reference ishlatildi
    stock_ledger = models.ForeignKey('stock.StockLedger', on_delete=models.SET_NULL, null=True, blank=True, related_name='correction_ledgers')
    money_transaction = models.ForeignKey('finance.MoneyTransaction', on_delete=models.SET_NULL, null=True, blank=True, related_name='correction_ledgers')
    debt = models.ForeignKey('debts.Debt', on_delete=models.SET_NULL, null=True, blank=True, related_name='correction_ledgers')

    amount = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True)
    money_amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=8, blank=True)
    old_values = models.JSONField(default=dict, blank=True)
    new_values = models.JSONField(default=dict, blank=True)
    delta_values = models.JSONField(default=dict, blank=True)
    note = models.TextField(blank=True)
    applied_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='applied_correction_ledgers')
    applied_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['target_entity_type','target_entity_id']),
            models.Index(fields=['domain','action','created_at']),
            models.Index(fields=['correction_request','domain']),
        ]

    def save(self, *args, **kwargs):
        if not self.ledger_number:
            stamp = timezone.now().strftime('%Y%m%d%H%M%S')
            self.ledger_number = f"CL-{stamp}-{secrets.token_hex(2).upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.ledger_number} · {self.domain} · {self.action}'
