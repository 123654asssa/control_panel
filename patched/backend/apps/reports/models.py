from django.contrib.auth.models import User
from django.db import models
from apps.common.models import TimeStampedModel


class ReportExportJob(TimeStampedModel):
    STATUS_CHOICES = [
        ('queued', 'Navbatda'),
        ('running', 'Tayyorlanmoqda'),
        ('done', 'Tayyor'),
        ('failed', 'Xatolik'),
    ]
    FORMAT_CHOICES = [('xlsx', 'Excel'), ('pdf', 'PDF')]

    title = models.CharField(max_length=180)
    report_type = models.CharField(max_length=80, db_index=True)
    period_label = models.CharField(max_length=120, blank=True)
    date_from = models.DateField(null=True, blank=True, db_index=True)
    date_to = models.DateField(null=True, blank=True, db_index=True)
    format = models.CharField(max_length=12, choices=FORMAT_CHOICES, default='xlsx')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued', db_index=True)
    file_path = models.CharField(max_length=500, blank=True)
    error_message = models.TextField(blank=True)
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='report_export_jobs')
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    rows_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['report_type', 'status', 'created_at'])]

    def __str__(self):
        return f'{self.title} ({self.status})'


class DailySummary(TimeStampedModel):
    date = models.DateField(unique=True, db_index=True)
    total_stock_in_qty = models.DecimalField(max_digits=20, decimal_places=3, default=0)
    total_stock_out_qty = models.DecimalField(max_digits=20, decimal_places=3, default=0)
    total_stock_in_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_sales_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_sales_paid = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_sales_debt = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_money_in = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_money_out = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    pending_approvals_count = models.PositiveIntegerField(default=0)
    pending_corrections_count = models.PositiveIntegerField(default=0)
    high_value_pending_count = models.PositiveIntegerField(default=0)
    payload = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'Kunlik summary {self.date}'


class MonthlySummary(TimeStampedModel):
    year = models.PositiveSmallIntegerField(db_index=True)
    month = models.PositiveSmallIntegerField(db_index=True)
    total_stock_in_qty = models.DecimalField(max_digits=20, decimal_places=3, default=0)
    total_stock_out_qty = models.DecimalField(max_digits=20, decimal_places=3, default=0)
    total_stock_in_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_sales_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_sales_paid = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_sales_debt = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_money_in = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_money_out = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    payload = models.JSONField(default=dict, blank=True)

    class Meta:
        unique_together = [('year', 'month')]
        ordering = ['-year', '-month']
        indexes = [models.Index(fields=['year', 'month'])]

    def __str__(self):
        return f'Oylik summary {self.month:02d}.{self.year}'


class WarehouseSnapshot(TimeStampedModel):
    date = models.DateField(db_index=True)
    warehouse_id = models.PositiveBigIntegerField(db_index=True)
    warehouse_name = models.CharField(max_length=180)
    product_id = models.PositiveBigIntegerField(db_index=True)
    product_name = models.CharField(max_length=180)
    quantity = models.DecimalField(max_digits=20, decimal_places=3, default=0)
    unit_symbol = models.CharField(max_length=24, blank=True)
    estimated_value = models.DecimalField(max_digits=20, decimal_places=2, default=0)

    class Meta:
        unique_together = [('date', 'warehouse_id', 'product_id')]
        ordering = ['warehouse_name', 'product_name']
        indexes = [models.Index(fields=['date', 'warehouse_id']), models.Index(fields=['date', 'product_id'])]

    def __str__(self):
        return f'{self.date} {self.warehouse_name} / {self.product_name}'


class DebtSnapshot(TimeStampedModel):
    date = models.DateField(db_index=True)
    partner_id = models.PositiveBigIntegerField(db_index=True)
    partner_name = models.CharField(max_length=180)
    we_owe_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    they_owe_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    overdue_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)

    class Meta:
        unique_together = [('date', 'partner_id')]
        ordering = ['partner_name']
        indexes = [models.Index(fields=['date', 'partner_id'])]

    def __str__(self):
        return f'{self.date} {self.partner_name}'


class DashboardCache(TimeStampedModel):
    cache_key = models.CharField(max_length=120, unique=True)
    period_label = models.CharField(max_length=120, blank=True)
    date_from = models.DateField(null=True, blank=True)
    date_to = models.DateField(null=True, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    valid_until = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ['cache_key']

    def __str__(self):
        return self.cache_key
