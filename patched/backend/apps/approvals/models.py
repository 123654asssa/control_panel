import secrets
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel
from apps.employees.models import Employee

ENTITY_TYPE_CHOICES = [
    ('stock_entry', 'Xomashyo kirim'),
    ('stock_output', 'Xomashyo chiqim'),
    ('sale', 'Savdo / Nasiya savdo'),
    ('money_transaction', 'Pul operatsiyasi'),
    ('debt_payment', 'Qarz to‘lovi'),
    ('correction_request', 'Tuzatish so‘rovi'),
]

STATUS_CHOICES = [
    ('pending', 'Tasdiq kutilmoqda'),
    ('approved', 'Tasdiqlandi'),
    ('rejected', 'Rad etildi'),
    ('returned', 'Tuzatishga qaytarildi'),
    ('cancelled', 'Bekor qilingan'),
]

PRIORITY_CHOICES = [
    ('normal', 'Oddiy'),
    ('high_value', 'Katta summa'),
    ('urgent', 'Shoshilinch'),
]

class Approval(TimeStampedModel):
    approval_number = models.CharField(max_length=40, unique=True, blank=True)
    entity_type = models.CharField(max_length=80, choices=ENTITY_TYPE_CHOICES, db_index=True)
    entity_id = models.PositiveBigIntegerField(db_index=True)
    title = models.CharField(max_length=255, blank=True)
    summary = models.JSONField(default=dict, blank=True)
    requested_by_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='requested_approvals')
    requested_by_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='requested_approvals')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='normal', db_index=True)
    is_high_value = models.BooleanField(default=False, db_index=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=8, blank=True)
    comment = models.TextField(blank=True)
    decision_comment = models.TextField(blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_approval_rows')
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status','priority','created_at']),
            models.Index(fields=['entity_type','entity_id']),
            models.Index(fields=['is_high_value','status']),
            models.Index(fields=['requested_by_employee','status']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['entity_type','entity_id'], name='uniq_approval_entity')
        ]

    def save(self, *args, **kwargs):
        if not self.approval_number:
            stamp = timezone.now().strftime('%Y%m%d%H%M%S')
            self.approval_number = f"TS-{stamp}-{secrets.token_hex(2).upper()}"
        super().save(*args, **kwargs)

    def mark_decided(self, status, user=None, comment=''):
        self.status = status
        self.approved_by = user
        self.approved_at = timezone.now()
        self.decision_comment = comment or self.decision_comment
        self.save(update_fields=['status','approved_by','approved_at','decision_comment','updated_at'])

    def __str__(self):
        return f'{self.approval_number} · {self.get_entity_type_display()} #{self.entity_id}'
