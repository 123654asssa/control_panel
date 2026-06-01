from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import models
from apps.common.models import TimeStampedModel, StatusChoices
from .services import normalize_name

class Unit(TimeStampedModel):
    code = models.SlugField(max_length=32, unique=True)
    name_uz = models.CharField(max_length=80)
    name_ru = models.CharField(max_length=80, blank=True)
    symbol = models.CharField(max_length=24)
    is_base = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.ACTIVE, db_index=True)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return self.symbol or self.name_uz

class Product(TimeStampedModel):
    TYPE_CHOICES = [
        ('raw_material', 'Xomashyo'),
        ('finished_product', 'Tayyor mahsulot'),
        ('helper_material', 'Yordamchi material'),
        ('waste', 'Chiqindi/qoldiq'),
        ('service', 'Xizmat'),
    ]
    name_uz = models.CharField(max_length=160)
    name_ru = models.CharField(max_length=160, blank=True)
    normalized_name = models.CharField(max_length=180, unique=True, db_index=True, editable=False)
    type = models.CharField(max_length=32, choices=TYPE_CHOICES, default='raw_material', db_index=True)
    default_unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name='default_products')
    min_stock_quantity = models.DecimalField(max_digits=18, decimal_places=3, default=0)
    min_reasonable_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    max_reasonable_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.ACTIVE, db_index=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ['name_uz']
        indexes = [models.Index(fields=['type','status']), models.Index(fields=['normalized_name'])]

    def save(self, *args, **kwargs):
        self.normalized_name = normalize_name(self.name_uz or self.name_ru)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name_uz

class ProductAlias(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='aliases')
    alias = models.CharField(max_length=160)
    normalized_alias = models.CharField(max_length=180, unique=True, db_index=True, editable=False)
    language = models.CharField(max_length=8, choices=[('uz','UZ'),('ru','RU'),('other','Other')], default='uz')
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['alias']

    def save(self, *args, **kwargs):
        self.normalized_alias = normalize_name(self.alias)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.alias} → {self.product}'

class UnitConversion(TimeStampedModel):
    from_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='conversions_from')
    to_unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='conversions_to')
    multiplier = models.DecimalField(max_digits=18, decimal_places=6)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = [('from_unit','to_unit')]
        ordering = ['from_unit__code','to_unit__code']

    def clean(self):
        if self.multiplier <= Decimal('0'):
            raise ValidationError('Multiplier 0 dan katta bo‘lishi kerak.')

    def __str__(self):
        return f'1 {self.from_unit.symbol} = {self.multiplier} {self.to_unit.symbol}'
