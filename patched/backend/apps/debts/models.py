from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel
from apps.employees.models import Employee
from apps.partners.models import Partner
from apps.finance.models import CURRENCY_CHOICES, PAYMENT_METHOD_CHOICES, STATUS_CHOICES, MoneyTransaction

class Debt(TimeStampedModel):
    TYPE_CHOICES = [('we_owe','Bizning qarzimiz'),('they_owe','Bizga qarz')]
    STATUS_CHOICES = [('open','Ochiq'),('partial','Qisman yopilgan'),('closed','Yopilgan'),('overdue','Muddati o‘tgan'),('problem','Muammoli'),('cancelled','Bekor qilingan')]
    debt_number = models.CharField(max_length=40, unique=True, blank=True)
    debt_type = models.CharField(max_length=20, choices=TYPE_CHOICES, db_index=True)
    partner = models.ForeignKey(Partner, on_delete=models.PROTECT, related_name='debts')
    related_type = models.CharField(max_length=80, blank=True, db_index=True)
    related_id = models.PositiveBigIntegerField(null=True, blank=True, db_index=True)
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    remaining_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    currency = models.CharField(max_length=8, choices=CURRENCY_CHOICES, default='UZS')
    due_date = models.DateField(null=True, blank=True, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open', db_index=True)
    created_by_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_debts')
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_debts')
    approved_at = models.DateTimeField(null=True, blank=True)
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['debt_type','status','due_date']), models.Index(fields=['partner','status']), models.Index(fields=['related_type','related_id'])]

    def __str__(self):
        return self.debt_number or f'Qarz #{self.pk}'

class DebtPayment(TimeStampedModel):
    debt = models.ForeignKey(Debt, on_delete=models.PROTECT, related_name='payments')
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=8, choices=CURRENCY_CHOICES, default='UZS')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash')
    paid_at = models.DateTimeField(default=timezone.now)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='debt_payments')
    money_transaction = models.OneToOneField(MoneyTransaction, on_delete=models.SET_NULL, null=True, blank=True, related_name='debt_payment')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    is_high_value = models.BooleanField(default=False, db_index=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_debt_payments')
    approved_at = models.DateTimeField(null=True, blank=True)
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['debt','status']), models.Index(fields=['is_high_value','status'])]

    def __str__(self):
        return f'{self.debt} - {self.amount} {self.currency}'
