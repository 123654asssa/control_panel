from django.db import models
from apps.common.models import TimeStampedModel

class AuditLog(TimeStampedModel):
    SOURCE_CHOICES = [('web','Web'),('telegram_bot','Telegram bot'),('system','System')]
    user_id_snapshot = models.IntegerField(null=True, blank=True, db_index=True)
    employee_id_snapshot = models.IntegerField(null=True, blank=True, db_index=True)
    telegram_id_snapshot = models.BigIntegerField(null=True, blank=True, db_index=True)
    action = models.CharField(max_length=120, db_index=True)
    entity_type = models.CharField(max_length=120, blank=True, db_index=True)
    entity_id = models.CharField(max_length=64, blank=True, db_index=True)
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='web')
    note = models.TextField(blank=True)
    class Meta:
        indexes = [models.Index(fields=['entity_type','entity_id']), models.Index(fields=['created_at','action'])]
        ordering = ['-created_at']
    def __str__(self): return f'{self.created_at:%Y-%m-%d %H:%M} {self.action}'
