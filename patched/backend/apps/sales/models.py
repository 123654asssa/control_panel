from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from apps.catalog.models import Product, Unit
from apps.common.models import TimeStampedModel
from apps.employees.models import Employee
from apps.finance.models import CURRENCY_CHOICES, PAYMENT_METHOD_CHOICES
from apps.partners.models import Partner
from apps.warehouses.models import Warehouse

STATUS_CHOICES = [('draft','Draft'),('pending','Tasdiq kutilmoqda'),('approved','Tasdiqlandi'),('rejected','Rad etildi'),('cancelled','Bekor qilindi')]
PAYMENT_TYPE_CHOICES = [('cash','Naqd'),('bank','Bank'),('partial','Qisman'),('debt','Nasiya'),('mixed','Aralash')]

class Sale(TimeStampedModel):
    SALE_TYPE_CHOICES = [
        ('cash_sale','Naqd savdo'), ('partial_sale','Qisman to‘lovli savdo'), ('debt_sale','Nasiya savdo'),
        ('raw_material_sale','Xomashyo savdosi'), ('finished_product_sale','Tayyor mahsulot savdosi'),
    ]
    sale_number = models.CharField(max_length=40, unique=True, blank=True)
    customer = models.ForeignKey(Partner, on_delete=models.PROTECT, related_name='sales')
    sale_type = models.CharField(max_length=40, choices=SALE_TYPE_CHOICES, default='cash_sale', db_index=True)
    source_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='sales')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='sales')
    quantity = models.DecimalField(max_digits=18, decimal_places=3)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='sales')
    base_quantity = models.DecimalField(max_digits=18, decimal_places=3, default=0)
    base_unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='sale_base_units')
    price_per_unit = models.DecimalField(max_digits=18, decimal_places=2)
    total_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    paid_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    debt_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    currency = models.CharField(max_length=8, choices=CURRENCY_CHOICES, default='UZS')
    payment_type = models.CharField(max_length=16, choices=PAYMENT_TYPE_CHOICES, default='cash')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='cash')
    due_date = models.DateField(null=True, blank=True)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    is_high_value = models.BooleanField(default=False, db_index=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_sales')
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_reason = models.TextField(blank=True)
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['sale_type','status','created_at']), models.Index(fields=['customer','created_at']),
            models.Index(fields=['product','source_warehouse']), models.Index(fields=['is_high_value','status']),
        ]

    def __str__(self):
        return self.sale_number or f'Savdo #{self.pk}'
