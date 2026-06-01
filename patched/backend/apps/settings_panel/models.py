from django.db import models
from django.conf import settings
from apps.common.models import TimeStampedModel

class SystemSetting(TimeStampedModel):
    key = models.SlugField(unique=True)
    value = models.JSONField(default=dict)
    description = models.TextField(blank=True)
    is_sensitive = models.BooleanField(default=False)
    def __str__(self): return self.key

class HighValueRule(TimeStampedModel):
    usd_limit = models.DecimalField(max_digits=18, decimal_places=2, default=settings.HIGH_VALUE_USD_LIMIT)
    uzs_limit = models.DecimalField(max_digits=20, decimal_places=2, default=settings.HIGH_VALUE_UZS_LIMIT)
    require_file = models.BooleanField(default=True)
    require_comment = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    def __str__(self): return f'USD>{self.usd_limit} yoki UZS>{self.uzs_limit}'
