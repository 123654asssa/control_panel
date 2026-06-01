from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel
from apps.catalog.models import Product, Unit
from apps.employees.models import Employee
from apps.warehouses.models import Warehouse

STATUS_CHOICES = [
    ('draft','Draft'),
    ('pending','Tasdiq kutilmoqda'),
    ('approved','Tasdiqlandi'),
    ('rejected','Rad etildi'),
    ('cancelled','Bekor qilindi'),
]

PAYMENT_TYPE_CHOICES = [
    ('cash','Naqd'),
    ('bank','Bank'),
    ('partial','Qisman'),
    ('debt','Nasiya'),
    ('mixed','Aralash'),
]

CURRENCY_CHOICES = [('UZS','So‘m'),('USD','Dollar')]

class StockEntry(TimeStampedModel):
    entry_number = models.CharField(max_length=40, unique=True, blank=True)
    supplier_name = models.CharField(max_length=180, blank=True)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='stock_entries')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='stock_entries')
    quantity = models.DecimalField(max_digits=18, decimal_places=3)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='stock_entries')
    base_quantity = models.DecimalField(max_digits=18, decimal_places=3, default=0)
    base_unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='stock_entry_base_units')
    price_per_unit = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    currency = models.CharField(max_length=8, choices=CURRENCY_CHOICES, default='UZS')
    payment_type = models.CharField(max_length=16, choices=PAYMENT_TYPE_CHOICES, default='cash')
    paid_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    debt_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    vehicle_number = models.CharField(max_length=40, blank=True)
    driver_name = models.CharField(max_length=120, blank=True)
    document_number = models.CharField(max_length=80, blank=True)
    humidity_percent = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    comment = models.TextField(blank=True)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_entries')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    is_high_value = models.BooleanField(default=False, db_index=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_stock_entries')
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status','created_at']), models.Index(fields=['product','warehouse']), models.Index(fields=['is_high_value','status'])]

    def __str__(self):
        return self.entry_number or f'Kirim #{self.pk}'

class StockOutput(TimeStampedModel):
    OUTPUT_TYPE_CHOICES = [
        ('production','Ishlab chiqarishga'),
        ('sale','Savdoga'),
        ('debt_sale','Nasiya savdoga'),
        ('transfer','Omborlararo'),
        ('waste','Chiqindi'),
        ('return','Qaytarish'),
        ('other','Boshqa'),
    ]
    output_number = models.CharField(max_length=40, unique=True, blank=True)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='stock_outputs')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='stock_outputs')
    quantity = models.DecimalField(max_digits=18, decimal_places=3)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='stock_outputs')
    base_quantity = models.DecimalField(max_digits=18, decimal_places=3, default=0)
    base_unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='stock_output_base_units')
    output_type = models.CharField(max_length=24, choices=OUTPUT_TYPE_CHOICES, default='production', db_index=True)
    receiver_name = models.CharField(max_length=180, blank=True)
    purpose = models.CharField(max_length=220, blank=True)
    comment = models.TextField(blank=True)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_outputs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_stock_outputs')
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status','created_at']), models.Index(fields=['product','warehouse']), models.Index(fields=['output_type','status'])]

    def __str__(self):
        return self.output_number or f'Chiqim #{self.pk}'

class StockLedger(TimeStampedModel):
    DIRECTION_CHOICES = [('in','Kirim'),('out','Chiqim')]
    OPERATION_CHOICES = [
        ('entry','Kirim'),
        ('output','Chiqim'),
        ('production_input','Ishlab chiqarishga'),
        ('sale','Savdo'),
        ('debt_sale','Nasiya savdo'),
        ('transfer','Transfer'),
        ('correction','Tuzatish'),
        ('inventory_adjustment','Inventarizatsiya'),
        ('return','Qaytarish'),
        ('waste','Chiqindi'),
    ]
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='ledger_rows')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='ledger_rows')
    operation_type = models.CharField(max_length=32, choices=OPERATION_CHOICES, db_index=True)
    direction = models.CharField(max_length=8, choices=DIRECTION_CHOICES, db_index=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=3)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='ledger_units')
    base_quantity = models.DecimalField(max_digits=18, decimal_places=3)
    base_unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='ledger_base_units')
    source_type = models.CharField(max_length=80, db_index=True)
    source_id = models.PositiveBigIntegerField(db_index=True)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_ledger_rows')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='approved', db_index=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_stock_ledger')
    approved_at = models.DateTimeField(default=timezone.now)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['warehouse','product','status']),
            models.Index(fields=['source_type','source_id']),
            models.Index(fields=['created_at','operation_type']),
        ]
        unique_together = [('source_type','source_id','operation_type','direction')]

    def __str__(self):
        return f'{self.product} {self.direction} {self.base_quantity} {self.base_unit}'
