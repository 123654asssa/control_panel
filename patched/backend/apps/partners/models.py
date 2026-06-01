from django.db import models
from apps.common.models import TimeStampedModel, StatusChoices
from .services import normalize_partner_name

class Partner(TimeStampedModel):
    TYPE_CHOICES = [
        ('supplier', 'Yetkazib beruvchi'),
        ('customer', 'Mijoz'),
        ('both', 'Mijoz + yetkazib beruvchi'),
    ]
    name = models.CharField(max_length=180)
    normalized_name = models.CharField(max_length=200, db_index=True, editable=False)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='customer', db_index=True)
    phone = models.CharField(max_length=40, blank=True, db_index=True)
    second_phone = models.CharField(max_length=40, blank=True)
    inn = models.CharField(max_length=32, blank=True, db_index=True)
    address = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.ACTIVE, db_index=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['type','status']),
            models.Index(fields=['normalized_name','phone']),
            models.Index(fields=['inn']),
        ]

    def save(self, *args, **kwargs):
        self.normalized_name = normalize_partner_name(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class PartnerAlias(TimeStampedModel):
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name='aliases')
    alias = models.CharField(max_length=180)
    normalized_alias = models.CharField(max_length=200, unique=True, db_index=True, editable=False)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['alias']

    def save(self, *args, **kwargs):
        self.normalized_alias = normalize_partner_name(self.alias)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.alias} → {self.partner}'
