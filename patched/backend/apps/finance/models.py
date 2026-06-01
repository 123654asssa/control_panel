from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel
from apps.employees.models import Employee
from apps.partners.models import Partner

STATUS_CHOICES = [
    ('draft','Draft'), ('pending','Tasdiq kutilmoqda'), ('approved','Tasdiqlandi'),
    ('rejected','Rad etildi'), ('cancelled','Bekor qilindi'),
]
CURRENCY_CHOICES = [('UZS','So‘m'),('USD','Dollar')]
PAYMENT_METHOD_CHOICES = [('cash','Naqd'),('bank','Bank'),('card','Karta'),('other','Boshqa')]

class MoneyTransaction(TimeStampedModel):
    TYPE_CHOICES = [
        ('money_in','Pul kirim / Pul oldim'),
        ('money_out','Pul chiqim / Pul berdim'),
        ('debt_payment_received','Bizga qarz to‘lovi'),
        ('debt_payment_paid','Bizning qarz to‘lovi'),
        ('sale_payment','Savdo puli'),
        ('purchase_payment','Xarid puli'),
        ('expense','Xarajat'),
        ('refund','Qaytarish'),
        ('correction','Tuzatish'),
    ]
    transaction_number = models.CharField(max_length=40, unique=True, blank=True)
    type = models.CharField(max_length=40, choices=TYPE_CHOICES, db_index=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=8, choices=CURRENCY_CHOICES, default='UZS')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash')
    partner = models.ForeignKey(Partner, on_delete=models.PROTECT, null=True, blank=True, related_name='money_transactions')
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='money_transactions')
    related_type = models.CharField(max_length=80, blank=True, db_index=True)
    related_id = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)
    description = models.CharField(max_length=255, blank=True)
    comment = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    is_high_value = models.BooleanField(default=False, db_index=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_money_transactions')
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['type','status','created_at']),
            models.Index(fields=['employee','created_at']),
            models.Index(fields=['partner','created_at']),
            models.Index(fields=['is_high_value','status']),
            models.Index(fields=['related_type','related_id']),
        ]

    def __str__(self):
        return self.transaction_number or f'Pul #{self.pk}'

    @property
    def is_inflow(self):
        return self.type in ['money_in','debt_payment_received','sale_payment','refund']

    @property
    def is_outflow(self):
        return self.type in ['money_out','debt_payment_paid','purchase_payment','expense']
